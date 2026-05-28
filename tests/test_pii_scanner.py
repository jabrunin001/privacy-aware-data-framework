from src.detect.pii_scanner import scan_table, ColumnPIIType


def test_email_detected_by_name_and_value():
    rows = [{"customer_id": "c_1", "email": "alice@example.com"}]
    findings = scan_table("customers", rows)
    email_finding = next(f for f in findings if f.column == "email")
    assert email_finding.pii_type == ColumnPIIType.EMAIL
    assert email_finding.detection_source in {"name", "regex"}


def test_phone_detected_by_regex():
    rows = [{"id": "1", "contact_value": "415-555-0100"}]
    findings = scan_table("ledger", rows)
    assert any(f.pii_type == ColumnPIIType.PHONE for f in findings)


def test_non_pii_column_not_flagged():
    rows = [{"customer_id": "c_1", "product": "streaming_basic"}]
    findings = scan_table("orders", rows)
    assert not any(f.column == "product" for f in findings)


def test_free_text_with_person_name_flagged_via_ner():
    rows = [{"id": "1", "body": "Please refund Alice Johnson."}]
    findings = scan_table("tickets", rows)
    flagged = [f for f in findings if f.column == "body"]
    assert any(f.pii_type == ColumnPIIType.NAME_IN_FREE_TEXT for f in flagged)
