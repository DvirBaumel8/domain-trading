# Marketplace review checklist

Source: https://marketplace.gohighlevel.com/docs/oauth/AppReviewGuidelines (sections 1-10). App type: **Standard**.
Offline checks are enforced by `tests/test_legal.py`.

## Cannot be met until the app is deployed on a verified HTTPS domain
- **3 Installation: redirect URL** (`https://<domain>/oauth/callback`) must be set and verified in the Marketplace app settings.
- **2.5 Media: real screenshots.** The files in `listing/assets/` are **placeholders** drawn from the app's own page layout; replace them with real screenshots after deploy.
- **4.1 Loom demo.** Must be recorded on the deployed app.
- **6.2 / 6.3** HTTPS transport and the embedded page check can only be shown live.
- **7 Support:** the real address replacing `SUPPORT_EMAIL_PLACEHOLDER`, and the real publisher name replacing `PUBLISHER_NAME_PLACEHOLDER`, in `LISTING.md` and `legal.py`.

## 1. App Type Guidelines: Standard vs Whitelabel Apps
Standard app. Factual HighLevel mentions only, no logo.

### 1.1 Standard / Non-Whitelabel Apps
Met: `listing/LISTING.md`, `legal.py`, `listing/assets/` (no HighLevel logo; test-enforced).

### 1.2 Whitelabel Apps
Not applicable (Standard app). Needs human: select "Standard" in the Marketplace app settings.

## 2. App Catalog Requirements

### 2.1 Naming & Branding
Met: neutral name "AI Answer Tracker" (`LISTING.md`). Needs human: publisher name (placeholder).

### 2.2 Logos & Visual Identity
Met: `listing/assets/icon.svg` is the app's own mark; no third-party logos. Needs human: upload the icon.

### 2.3 Disclaimers
Met: disclaimer sentence in `LISTING.md` and in the footer of `/privacy`, `/terms`, `/support`, and in the screenshot placeholders.

### 2.4 App Description
Met: `LISTING.md` (what it does, who it is for, value, costs, setup requirements, limits). Needs human: proofread once more.

### 2.5 Media: Images and Videos
Placeholders in `listing/assets/screenshot-1.svg`, `-2.svg`, `-3.svg`. Needs human: real screenshots after deploy (PNG), no internal words visible.

## 3. Installation & Setup
Met: OAuth install in `oauth.py`, setup steps in `LISTING.md`. Needs human: redirect URL on the verified HTTPS domain; test a real install.

### 3.1 Whitelabel Installation Requirements
Not applicable (Standard app).

### 3.2 Standard Installation Requirements
Met: factual HighLevel references only (`LISTING.md`, `legal.py`).

## 4. Submission Review Materials

### 4.1 Loom Demo Requirement
Needs human: record the Loom with the script below, on the deployed app.

## 5. Performance & Reliability

### 5.1 Core Functionality
Met in code and tests (`runs.py`, `page.py`, `tests/`). Needs human: confirm every feature in the listing works live.

### 5.2 Performance Standards
Needs human: check page speed and error messages live.

### 5.3 Data Sync Apps
Not applicable: the app does not sync data into HighLevel (read-only).

### 5.4 Embedded Apps: iFrame / Custom Cards
Met: responsive page (`page.py`, `static/page.css`). Needs human: check inside HighLevel after deploy.

## 6. Security, Privacy & Compliance

### 6.1 Access Control
Met: one read-only scope, justified in `SCOPES.md` and `LISTING.md`.

### 6.2 Data Security
Met in code: tokens encrypted at rest (`store.py`), keys only in environment, no secrets in pages (test-enforced). Needs human: HTTPS on the deployed domain.

### 6.3 Embedded App Verification
Met: identity only from HighLevel's encrypted context (`page.py`). Needs human: verify live.

### 6.4 Legal Documentation
Met: `/privacy`, `/terms` in `legal.py`. Needs human: legal review; public URLs after deploy.

## 7. Support Requirements
Met: `/support` and `LISTING.md` (email, first response within 24 hours, by the publisher). Needs human: real email address.

## 8. Uninstallation & Disconnection
Met: explained in `LISTING.md`, `/privacy`, `/support`; the UNINSTALL webhook deletes data (`oauth.py`, `store.delete_location`). Needs human: configure the webhook URL and test an uninstall live.

## 9. Prohibited Apps
Met: no marketplace, no data harvesting beyond the listed fields, all costs shown in `LISTING.md`, one read-only scope.

## 10. Fraud Prevention & Verification
Needs human: identity and domain verification by the publisher.

---

## Loom demo script (for a human to record, about 5 minutes)
1. **Intro (10 s):** name, publisher, one sentence on what the app does. Say the disclaimer.
2. **Install:** open the Marketplace listing, press install on a test business account, approve the read-only access, show the success page.
3. **Setup:** open the app from the menu; show the default questions; edit them; save.
4. **Main flow:** press Run now; explain that each question goes to OpenAI, Google (Gemini), Anthropic and Perplexity (depending on the plan).
5. **Result:** show mention rates, the table (named or not, position, competitors, sources), the trend chart. Say how often it runs and the data flow (read business details; send questions to the engines; store short excerpts).
6. **Error case:** open the app page outside HighLevel (shows "Open this page from inside HighLevel."); press Run now twice to show the once-every-24-hours message.
7. **Uninstall:** remove the app in HighLevel; explain that access is removed and stored data deleted, and that billing is cancelled separately in HighLevel. Show `/privacy` and `/support`.
