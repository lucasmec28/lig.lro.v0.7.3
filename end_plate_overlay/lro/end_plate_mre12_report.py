"""Compatibility entry point for existing MRE1/2 callers."""
def create_mre12_report(c,detailed=False):
    from .end_plate_moment_summary import brief_report,complete_report
    return complete_report(c) if detailed else brief_report(c)
