from app.editorial import may_auto_publish, requires_human_review

def test_unapproved_source_requires_review():
    assert requires_human_review("A local event", source_approved=False, reuse_permitted=True)

def test_sensitive_claim_requires_review():
    assert requires_human_review("A politician faces allegations", source_approved=True, reuse_permitted=True)

def test_high_impact_never_auto_publishes():
    assert not may_auto_publish(source_approved=True, reuse_permitted=True,
        quality_passed=True, high_impact=True, human_review_required=False)

def test_safe_approved_item_can_pass_policy_gate():
    assert may_auto_publish(source_approved=True, reuse_permitted=True,
        quality_passed=True, high_impact=False, human_review_required=False)
