SENSITIVE_TERMS = {
    "election", "terror", "murder", "rape", "assault", "death", "casualty",
    "outbreak", "epidemic", "fraud", "corruption", "defamation", "accused",
    "allegation", "scandal", "private individual"
}

def requires_human_review(text: str, *, source_approved: bool, reuse_permitted: bool) -> bool:
    normalized = text.casefold()
    sensitive = any(term in normalized for term in SENSITIVE_TERMS)
    return (not source_approved) or (not reuse_permitted) or sensitive

def may_auto_publish(*, source_approved: bool, reuse_permitted: bool,
                     quality_passed: bool, high_impact: bool,
                     human_review_required: bool) -> bool:
    return all((source_approved, reuse_permitted, quality_passed)) and not high_impact and not human_review_required
