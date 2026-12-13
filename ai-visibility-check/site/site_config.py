"""Single source for business details shown on the site. Static pages use the {{BUSINESS_ADDRESS}} and
{{SUPPORT_EMAIL}} tokens, filled in at serve time by server.render_page(). Both values come from the environment
(AVC_BUSINESS_ADDRESS, AVC_SUPPORT_EMAIL); the repo is public and holds no default. Unset gives an empty string."""
import os

BUSINESS_ADDRESS = os.environ.get("AVC_BUSINESS_ADDRESS", "").strip()
# Where customers reach us (same address as the contact line on the site pages).
SUPPORT_EMAIL = os.environ.get("AVC_SUPPORT_EMAIL", "").strip()
