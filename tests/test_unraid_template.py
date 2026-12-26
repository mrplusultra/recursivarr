import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_unraid_template_has_community_apps_fields():
    root = ET.parse(ROOT / "unraid" / "recursivarr.xml").getroot()
    for tag in ("Name", "Repository", "Overview", "Support", "Project", "Category", "Icon", "TemplateURL"):
        assert (root.findtext(tag) or "").strip(), tag
    ports = {c.get("Target") for c in root.findall("Config") if c.get("Type") == "Port"}
    assert "8787" in ports
    assert root.findtext("Icon").startswith("https://raw.githubusercontent.com/")


def test_ca_profile_has_profile_and_icon():
    root = ET.parse(ROOT / "ca_profile.xml").getroot()
    assert (root.findtext("Profile") or "").strip()
    assert root.findtext("Icon").startswith("https://raw.githubusercontent.com/")
    assert (ROOT / "LICENSE").is_file()
