"""Print the RBAC authorization matrix (3 roles x 5 MCP tools + document ACL)."""

from __future__ import annotations

from src.security.rbac import DEFAULT_TOOL_PERMISSIONS, RBACPolicy

ROLES = ("employee", "hr", "it_admin")


def run_matrix() -> None:
    policy = RBACPolicy()
    tools = sorted(DEFAULT_TOOL_PERMISSIONS.keys())

    header = f"{'TOOL':22s} | " + " | ".join(f"{r:^10s}" for r in ROLES)
    print(header)
    print("-" * len(header))
    for tool in tools:
        cells = [("ALLOW" if policy.can_call_tool(r, tool) else "DENY") for r in ROLES]
        print(f"{tool:22s} | " + " | ".join(f"{c:^10s}" for c in cells))

    print("\nDocument ACL checks:")
    for label, acl in [("company (public)", ["employee"]), ("people_hr", ["employee", "hr"]), ("finance/hr_rewards", ["hr"]), ("it_admin ops", ["it_admin"])]:
        cells = [("ALLOW" if RBACPolicy.can_access_doc(r, acl) else "DENY") for r in ROLES]
        print(f"{label:22s} | " + " | ".join(f"{c:^10s}" for c in cells))


if __name__ == "__main__":
    run_matrix()
