# patch-litellm-jwt-email.py
"""CVE-2026-93355 carry. Identical in both image contexts; no extra dependency."""
import argparse
import ast
import asyncio
import copy
import __future__
from pathlib import Path
from types import SimpleNamespace


MARKER = "# ponytail: CVE-2026-93355; retire when upstream verifies JWT email."


def method(source, class_name, name):
    tree = ast.parse(source)
    owner, = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name]
    node, = [node for node in owner.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
    return node


def module_function(source, name):
    node, = [node for node in ast.parse(source).body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name]
    return node


def verify_upstream_auth_core(source, source_path):
    """LiteLLM 1.112+ moved JWT admission into gateway-auth-core.

    The old JWTHandler patch point no longer exists. Verify the installed Python/Rust
    boundary carries email_verified into the collision-safe repository resolver and
    that untrusted truthy values are not normalized as verified.
    """
    tree = ast.parse(source)
    claim_reading, = [node for node in tree.body
                      if isinstance(node, ast.ClassDef) and node.name == "ClaimReading"]
    assert any(isinstance(node, ast.FunctionDef) and node.name == "get_user_email"
               for node in claim_reading.body)

    auth_source = source_path.with_name("auth_checks.py").read_text()
    host_source = (source_path.parent / "host" / "answer.py").read_text()
    repository_source = (source_path.parents[2] / "repositories" / "user_repository.py").read_text()

    # The Rust core's host question must carry the verification claim through the
    # Python boundary, and auth_checks must pass it to the collision-safe resolver.
    assert "read_email_verified(email_verified)" in host_source
    assert "email_verified=email_verified" in auth_source
    assert "UserRepository(prisma_client).resolve_for_auth(" in auth_source
    assert "email_verified=email_verified" in repository_source
    assert "RustUserRepository).resolve(" in repository_source
    assert "links_any_user=_email_fallback_links_any_user()" in auth_source

    read_verified = copy.deepcopy(module_function(auth_source, "read_email_verified"))
    read_verified.decorator_list = []

    def str_to_bool(value):
        normalized = value.strip().lower()
        if normalized == "true":
            return True
        if normalized == "false":
            return False
        return None

    namespace = {"str_to_bool": str_to_bool, "object": object, "bool": bool}
    exec(compile(ast.Module(body=[read_verified], type_ignores=[]),
                 "<installed email verification normalizer>", "exec",
                 flags=__future__.annotations.compiler_flag), namespace)
    normalize = namespace["read_email_verified"]
    assert normalize(True) is True
    for value in (None, False, 0, 1, {}, [], "yes", ""):
        assert normalize(value) is not True
    assert normalize("true") is True and normalize("false") is False

    print("CVE-2026-93355: upstream gateway-auth-core verification and collision-safe resolver chain validated")


def verify(source, auth_source):
    # Execute the installed methods' actual code; isolate provider/database imports.
    email = copy.deepcopy(method(source, "JWTHandler", "get_user_email"))
    info = copy.deepcopy(method(source, "JWTAuthManager", "get_user_info"))
    email.decorator_list = []
    info.decorator_list = []

    def nested(data, key_path, default):
        for part in key_path.split("."):
            if not isinstance(data, dict) or part not in data:
                return default
            data = data[part]
        return data

    fuzzy, = [node for node in ast.parse(auth_source).body
              if isinstance(node, ast.AsyncFunctionDef) and node.name == "_get_fuzzy_user_object"]
    fuzzy.decorator_list = []

    class Users:
        def __init__(self):
            self.email_lookups = 0
            self.bindings = []

        async def find_unique(self, **kwargs):
            return None

        async def find_first(self, **kwargs):
            self.email_lookups += 1
            return SimpleNamespace(user_id="victim")

        async def update(self, **kwargs):
            self.bindings.append(kwargs)

    users = Users()

    async def link_by_email(prisma_client, row, sso_user_id):
        if row is not None:
            users.bindings.append({"data": {"sso_user_id": sso_user_id}})
        return row

    namespace = {
        "get_nested_value": nested,
        "asyncio": asyncio,
        "_user_table": lambda repo: users,
        "UserRepository": lambda client, **kwargs: SimpleNamespace(table=users),
        "_email_fallback_links_any_user": lambda: False,
        "email_equals": lambda value: value,
        "_link_by_email": link_by_email,
    }
    module = ast.Module(body=[email, info, fuzzy], type_ignores=[])
    exec(compile(module, "<installed JWT email methods>", "exec",
                 flags=__future__.annotations.compiler_flag), namespace)

    class Handler:
        LITELLM_USER_EMAIL_CLAIM = "_litellm_user_email"
        litellm_jwtauth = SimpleNamespace(user_email_jwt_field="email")
        get_user_email = namespace["get_user_email"]

        def _has_trusted_issuer_normalized_claim(self, token, claim):
            return token.get("trusted") is True and claim in token

        def is_enforced_email_domain(self):
            return False

        def get_user_id(self, token, default_value):
            return token.get("sub", default_value)

    async def check():
        handler = Handler()
        for value in (None, False, "true", "false", 0, 1, {}, []):
            token = {"email": "victim@example.org"}
            if value is not None:
                token["email_verified"] = value
            assert handler.get_user_email(token, "unsafe-default") is None
            assert await namespace["get_user_info"](handler, token) == (None, None, None)
            token["sub"] = "attacker-subject"
            assert await namespace["get_user_info"](handler, token) == ("attacker-subject", None, None)
            user_id, user_email, _ = await namespace["get_user_info"](handler, token)
            assert await namespace["_get_fuzzy_user_object"](None, sso_user_id=user_id, user_email=user_email) is None
            await asyncio.sleep(0)
            assert users.email_lookups == 0 and users.bindings == []
            token.update(trusted=True, _litellm_user_email="victim@example.org")
            assert handler.get_user_email(token, None) is None

        verified = {"email": "valid@example.org", "email_verified": True}
        assert await namespace["get_user_info"](handler, verified) == ("valid@example.org", "valid@example.org", None)
        verified["sub"] = "valid-subject"
        user_id, user_email, _ = await namespace["get_user_info"](handler, verified)
        linked = await namespace["_get_fuzzy_user_object"](None, sso_user_id=user_id, user_email=user_email)
        await asyncio.sleep(0)
        assert linked.user_id == "victim" and users.email_lookups == 1
        assert users.bindings[0]["data"] == {"sso_user_id": "valid-subject"}
        assert await namespace["get_user_info"](handler, verified) == ("valid-subject", "valid@example.org", None)
        assert await namespace["get_user_info"](handler, {"sub": "subject-only"}) == ("subject-only", None, None)
        handler.litellm_jwtauth = SimpleNamespace(user_email_jwt_field="profile.email")
        assert handler.get_user_email({"profile": {"email": "nested@example.org"}, "email_verified": True}, None) == "nested@example.org"
        assert handler.get_user_email({"profile": {"email": "nested@example.org"}}, None) is None

    asyncio.run(check())
    print("CVE-2026-93355: unverified email fallback blocked; verified email and subject identity preserved")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    source = args.source.read_text()
    if args.source.name == "jwt.py":
        assert MARKER not in source, "Legacy carry unexpectedly present in upstream auth core"
        verify_upstream_auth_core(source, args.source)
        return
    auth_source = args.source.with_name("auth_checks.py").read_text()
    if not args.verify:
        assert MARKER not in source, "Already patched"
        node = method(source, "JWTHandler", "get_user_email")
        # Both pinned releases must retain the reviewed normalized/email field paths.
        body = ast.get_source_segment(source, node)
        assert "LITELLM_USER_EMAIL_CLAIM" in body and "user_email_jwt_field" in body
        lines = source.splitlines(keepends=True)
        lines.insert(node.body[0].lineno - 1,
                     "        " + MARKER + "\n"
                     "        if token.get(\"email_verified\") is not True:\n"
                     "            return None\n")
        source = "".join(lines)
        compile(source, str(args.source), "exec")
        verify(source, auth_source)
        args.source.write_text(source)
    else:
        assert MARKER in source, "Missing JWT email verification patch"
        verify(source, auth_source)


if __name__ == "__main__":
    main()
