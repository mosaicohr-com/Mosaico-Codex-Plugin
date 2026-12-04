#!/usr/bin/env python3
"""The Mosaico page (Claude package only): the asset is the recorded source, shows screens only, and its skill installs one copy per person."""

from __future__ import annotations

import hashlib
import json
import re

from skill_text import CLAUDE, CODEX, ROOT, check, flat, read, skill, words

ASSETS = CLAUDE / "assets"
NAME = "mosaico-page-install"
# Server-only know-how and secrets: none of it may be in the page (phrases from the run guidance, the moved tokens, key shapes).
# The 75 tools the page was released with (mosaico-page@1.6.73, main-v2 64ebb4f6f): the Methodology conversion tools are gone.
EXPECTED_TOOLS = (
    "get_daily_brief", "get_account_view", "start_acting", "get_acting_status", "stop_acting", "get_teams_analytics_view",
    "reseller_list_customers", "reseller_list_customer_components", "reseller_list_customer_members", "reseller_get_customer_detail",
    "install_methodology_component", "reseller_add_customer", "set_reseller_branding", "get_flows_view", "get_flow_view",
    "get_flow_people_view", "get_flow_step_answers", "get_flow_answers", "save_step_answer", "add_step_file", "get_step_file",
    "remove_step_file", "set_task_due_date", "approve_task_completion", "send_task_back", "set_my_step_status", "delete_process",
    "get_methodology_view", "set_reseller_terminology", "edit_methodology_component", "get_teams_view", "get_team_member_view",
    "get_person_capability_history", "create_organization_users", "resend_invitation", "revoke_invitation", "delete_user",
    "set_self_assessment", "set_personal_target", "set_member_career_view", "set_member_role", "remove_person_position",
    "set_person_compliance_record", "batch_assign_teams", "batch_assign_positions", "batch_update_profile_fields",
    "set_person_capability_levels", "get_domains_view", "get_domain_view", "delete_domain_record", "set_position_capability_requirements",
    "set_my_avatar", "get_notifications_view", "set_notification_settings", "get_permissions_view", "set_role_permission",
    "set_feature_availability", "get_usage_audit_view", "get_integrations_view", "revoke_integration_grant", "get_security_view",
    "get_usage_view", "get_agent_setup_view", "save_agent_setup_methodology", "save_agent_setup_voice_and_tone",
    "get_organizations_console_view", "get_foundation_library_promote_preview", "clean_organization", "incinerate_organization",
    "promote_foundation_library", "set_organization_pilot_access", "get_shared_pages_view", "shared_page_create", "shared_page_issue_key",
    "shared_page_revoke_key",
)
FORBIDDEN = (
    "system message", "pattern list", "agentInstructions", "step.guidance", "draftsToWrite", "sendRun.", "sourcing_plan_empty", "completion.mustContinue",
    "history-mismatch", "Standing answers for this recurring", "checklistReview", "Judge only the Lead", "A no ends the Lead", "Thin results call for a wider search",
    "A draft is only a draft: never approve", "Never reword to get past a refusal", "workNow", "outreach_start_run", "outreach_record_message",
)
SECRET_SHAPES = (r"sk-ant-[A-Za-z0-9_-]{10,}", r"AKIA[0-9A-Z]{16}", r"Bearer\s+[A-Za-z0-9._-]{20,}", r"-----BEGIN [A-Z ]*PRIVATE KEY", r"eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}", r"ghp_[A-Za-z0-9]{30,}")


def main() -> None:
    page = ASSETS / "mosaico-page.html"
    caps_file = ASSETS / "mosaico-page.capabilities.json"
    source = json.loads(read(ASSETS / "mosaico-page.source.json"))
    check(re.fullmatch(r"[0-9a-f]{40}", source["commit"]) is not None and source["release"] == "20261204a" and source["date"] == "2026-12-04", "the source record lacks commit, release or date")
    for name, path in (("mosaico-page.html", page), ("mosaico-page.capabilities.json", caps_file)):
        data = path.read_bytes()
        record = source["files"][name]
        check(hashlib.sha256(data).hexdigest() == record["sha256"], f"{name} is not the recorded source (checksum)")
        check(len(data) == record["bytes"], f"{name} size differs from the record")
    text = read(page)
    check("<title>Mosaico</title>" in text, "the page title is not Mosaico")
    # The page is a small readable loader over the public package mosaico-page, not an inline bundle.
    check(page.stat().st_size < 30_000, f"the page is {page.stat().st_size} bytes: it should be a small loader under 30 KB")
    scripts = re.findall(r"<script\b[^>]*\bsrc=\"([^\"]+)\"[^>]*>", text)
    # Design B (ADR-0022 amendment, 16 November 2026): the page script floats within major version 1 and is added by a small inline
    # script with a 15-minute refresh value, so it has no integrity value; React still comes from cdnjs with its integrity.
    package_url = "https://cdn.jsdelivr.net/npm/mosaico-page@1/dist/mosaico-page.js"
    check(text.count(package_url) == 1 and package_url not in scripts, "the page does not load exactly mosaico-page@1 from jsDelivr by its inline loader")
    check(re.search(r"mosaico-page@1\.\d", text) is None and "integrity" not in text.split(package_url)[1].split("</script>")[0], "the page pins one version or an integrity value: it must float within major version 1")
    for tag in re.findall(r"<script\b[^>]*\bsrc=[^>]*>", text):
        check(re.search(r'integrity="sha384-[A-Za-z0-9+/=]{64}"', tag) is not None, f"a script has no sha384 integrity: {tag[:90]}")
    allowed = ("cdnjs.cloudflare.com", "cdn.jsdelivr.net", "unpkg.com", "cdn.tailwindcss.com", "code.jquery.com")
    for url in scripts:
        check(re.match(r"https://([^/]+)/", url).group(1) in allowed, f"a script loads from a host the artifact runtime does not allow: {url}")
    check("cdnjs.cloudflare.com/ajax/libs/react/18.3.1/" in text and "cdnjs.cloudflare.com/ajax/libs/react-dom/18.3.1/" in text, "the page does not load React 18.3.1 from cdnjs")
    inline = [body for body in re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>(.*?)</script>", text, re.S)]
    check(all(len(body) < 5_000 for body in inline), "the page carries a large inline script: the bundle must not be inline")

    caps = json.loads(read(caps_file))
    servers = caps["mcp"]["servers"]
    check(len(servers) == 1 and servers[0]["server"] == "mosaico", "the capabilities do not name the one connector 'mosaico'")
    tools = servers[0]["tools"]
    check(len(tools) == 75 and len(set(tools)) == 75, f"the page should declare 75 distinct tools, not {len(tools)}")
    check(set(caps) == {"mcp", "assets", "downloads"} and caps["assets"] == {} and caps["downloads"] is True, "the capabilities hold more than mcp, empty assets and downloads")
    check(sorted(tools) == sorted(EXPECTED_TOOLS), f"the declared tools differ from the 75 the page was released with: {sorted(set(tools) ^ set(EXPECTED_TOOLS))}")
    # The page names its read tools in code; the write tools are named by the views it reads, so only the read ones are looked for.
    # The tool names now live in the package, so the loader names none of them; only undeclared names are checked.
    undeclared = set(re.findall(r"\b((?:get|reseller_list)_[a-z_]+_(?:view|brief|customers|components|members))\b", text)) - set(tools)
    check(not undeclared, f"the page names tools its capabilities do not declare: {sorted(undeclared)}")

    for needle in FORBIDDEN:
        check(needle not in text, f"the page carries server-only text: {needle}")
    for shape in SECRET_SHAPES:
        check(re.search(shape, text) is None, f"the page looks to carry a key or token: {shape}")

    check(not (CODEX / "assets").exists() and not (CODEX / "skills" / NAME).exists(), "the Codex package carries the page or its skill")
    body = skill("Claude", NAME)
    text_flat = flat(body)
    check(words(body) <= 400, "the page skill is not short")
    for needle in ("assets/mosaico-page.html", "unchanged", 'title "Mosaico"', 'icon "dashboard"', "assets/mosaico-page.capabilities.json", "~/.claude/mosaico-page-url",
                   "same link", "Never publish without the link when one exists", "Artifact tool", "named `mosaico`".replace("`", ""), "reconnect"):
        check(needle in text_flat, f"the page skill lacks: {needle}")
    for needle in ("mosaico-page@1", "Mosaico's own public package", "https://cdn.jsdelivr.net/npm/mosaico-page@1/dist/mosaico-page.js", "floating within major version 1",
                   "no integrity value", "Never pin", "swap it for another package", "read all of it", "ADR-0022"):
        check(needle in text_flat, f"the page skill lacks: {needle}")
    check(text_flat.count("without the link") == 1 and "second copy" in text_flat, "the page skill does not keep to one link per person")
    for rule in ("outreach_", "routine", "Lead", "step.", "checklist"):
        check(rule not in body, f"the page skill carries Mosaico method text: {rule}")
    readme = read(ROOT / "README.md")
    check("## The Mosaico page (Claude only)" in readme and "### 0.11.0" in readme and "### 0.16.5" in readme and "does not get the page or the skill" in flat(readme), "the README lacks the page section or note")
    print("PASS: the Mosaico page is the recorded small loader over the floating mosaico-page@1 (1.6.73 at release), declares exactly its 75 tools, carries no server-only text or keys, and its Claude-only skill installs one copy per person at one link.")


if __name__ == "__main__":
    main()
