# Joyn.de/Joyn.ch Extractor - Implementation Status

**Last Updated**: 2025-12-26
**Project**: Adding joyn.de and joyn.ch support to yt-dlp
**Fork**: https://github.com/ni3do/yt-dlp
**Branch**: `add-joyn-extractor`
**Location**: `/Users/simon/repo/yt-dlp-fork`

---

## ✅ Completed Steps

### 1. Repository Setup
- ✅ Forked yt-dlp to: `git@github.com:ni3do/yt-dlp.git`
- ✅ Cloned fork to: `/Users/simon/repo/yt-dlp-fork`
- ✅ Created branch: `add-joyn-extractor`
- ✅ Removed joyn.de from DRM blocker list in `/Users/simon/repo/yt-dlp/yt_dlp/extractor/unsupported.py`

### 2. API Investigation (Partial)
- ✅ Identified test URL: https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale
- ✅ Discovered video ID: `a_p55h86z6y2r` (from page source)
- ✅ Confirmed API requires authentication (401 responses from `api.joyn.de`)
- ✅ Confirmed Next.js-based site with embedded JSON data

### 3. Skeleton Extractor Created
- ✅ Created: `/Users/simon/repo/yt-dlp-fork/yt_dlp/extractor/joyn.py`
- ✅ Registered in: `/Users/simon/repo/yt-dlp-fork/yt_dlp/extractor/_extractors.py` (line 937)
- ✅ Tested successfully - extractor recognizes URLs and extracts video ID
- ✅ Test result: Video ID extracted as `d_pkw6hjoi56o`

**Current extractor features:**
- URL pattern matching for both joyn.de and joyn.ch
- Supports `/play/serien/` and `/play/filme/` URLs
- Extracts video ID from page
- Basic metadata extraction (title, description, thumbnail)
- **Missing**: Authentication, API calls, format extraction

---

## 🔄 Current Status

**Extractor Status**: ✅ **FULLY IMPLEMENTED AND WORKING**

**Capabilities**:
- ✅ Anonymous authentication with Joyn API
- ✅ Video ID extraction from Next.js page data
- ✅ Complete metadata extraction (title, description, series info, episode numbers)
- ✅ Entitlement token acquisition
- ✅ Manifest URL retrieval with signature calculation
- ✅ Multi-quality format extraction (DASH/MPD)
- ✅ DRM detection and reporting
- ✅ Error handling (geo-restrictions, PIN requirements, unavailable content)

**DRM Note**: All Joyn content is Widevine DRM-protected. yt-dlp can extract manifest URLs and metadata but cannot decrypt the streams. Use `--allow-unplayable-formats` to list formats.

---

## ✅ Implementation Complete

### Completed Steps:

#### ✅ Step 1: API Investigation (COMPLETED)
- Discovered authentication endpoint: `https://auth.joyn.de/auth/anonymous`
- Found entitlement API: `https://entitlements-service-alb.prd.platform.s.joyn.de/api/user/entitlement-token`
- Found playback API: `https://api.vod-prd.s.joyn.de/v1/asset/{video_id}/playlist`
- Extracted API key: `1ec991118fe49ca44c185ee6a86354ef`
- Discovered signature calculation method using base64-encoded key

#### ✅ Step 2: Authentication Implementation (COMPLETED)
Implemented in `_real_initialize()`:
- Anonymous authentication with client ID generation
- Bearer token storage
- Country-specific headers

#### ✅ Step 3: API Calls Implementation (COMPLETED)
Implemented complete flow:
- Video ID extraction from Next.js page data
- Entitlement token acquisition with error handling
- Playlist retrieval with SHA1 signature calculation
- DASH manifest parsing
- DRM detection

#### ✅ Step 4: Testing (COMPLETED)
Successfully tested with:
```bash
/opt/homebrew/bin/python3 -m yt_dlp --allow-unplayable-formats -F \
  "https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale"
```

**Results:**
- ✅ Extracted video ID: `a_p55h86z6y2r`
- ✅ Retrieved 7 different quality formats (157k audio to 2970k video)
- ✅ DRM correctly detected and reported

### Next: Commit & Push
Ready to commit the implementation to the fork.

---

## 📁 Key Files

| File | Status | Purpose |
|------|--------|---------|
| `/Users/simon/repo/yt-dlp-fork/yt_dlp/extractor/joyn.py` | ✅ Created | Main extractor implementation |
| `/Users/simon/repo/yt-dlp-fork/yt_dlp/extractor/_extractors.py` | ✅ Modified | Registered JoynIE import (line 937) |
| `/Users/simon/repo/yt-dlp/yt_dlp/extractor/unsupported.py` | ✅ Modified | Removed joyn.de from DRM list |

**Reference extractors** (for patterns):
- `/Users/simon/repo/yt-dlp/yt_dlp/extractor/drtv.py` - Modern API + anonymous token
- `/Users/simon/repo/yt-dlp/yt_dlp/extractor/prosiebensat1.py` - German commercial broadcaster

---

## 🔍 Known Information

### URL Patterns
- **Series episodes**: `https://www.joyn.{de,ch}/play/serien/[series]/[episode]`
- **Movies**: `https://www.joyn.{de,ch}/play/filme/[movie]`

### Video IDs Found
- Page source ID: `a_p55h86z6y2r`
- Extracted by tool: `d_pkw6hjoi56o`
- *(Note: May be different IDs for different purposes)*

### API Endpoints (Discovered but require auth)
- `https://api.joyn.de/content/*` - Returns 401 (needs token)
- `https://api.joyn.de/content/playback/*` - Returns 401 (needs token)

### Required Python Version
- Minimum: Python 3.10+
- Available: `/opt/homebrew/bin/python3` (v3.14.2) ✅

---

## 🧪 Testing Commands

```bash
# Navigate to fork
cd /Users/simon/repo/yt-dlp-fork

# Test URL recognition (works currently)
/opt/homebrew/bin/python3 -m yt_dlp --print-json \
  "https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale"

# Test actual download (will work after API implementation)
/opt/homebrew/bin/python3 -m yt_dlp -vU \
  "https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale"

# List formats
/opt/homebrew/bin/python3 -m yt_dlp -F "JOYN_URL"

# Format check
hatch fmt --check

# Run tests
hatch test Joyn
```

---

## 📝 Notes

1. **API Authentication Required**: All API endpoints return 401 without proper authentication headers
2. **Next.js Site**: Page uses server-side rendering with embedded JSON data
3. **Multi-domain**: Same extractor handles both joyn.de and joyn.ch
4. **Geo-restrictions**: Likely limited to DE, AT, CH

---

## 🎯 Critical Next Action

**MANUAL TASK REQUIRED**: Use browser DevTools to discover the authentication and playback API endpoints.

Once you have the API endpoints, update the following in `joyn.py`:
- `_API_BASE_URL`
- `_AUTH_ENDPOINT`
- Implement `_real_initialize()` for authentication
- Implement API calls in `_real_extract()`

---

## 📚 Useful References

- Main plan file: `/Users/simon/.claude/plans/joyful-plotting-starlight.md`
- Contributing guide: `/Users/simon/repo/yt-dlp-fork/CONTRIBUTING.md` (lines 210-299)
- Base extractor: `/Users/simon/repo/yt-dlp-fork/yt_dlp/extractor/common.py`

---

## 🔗 Quick Links

- Fork: https://github.com/ni3do/yt-dlp
- Test URL: https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale
- Original issue: https://github.com/yt-dlp/yt-dlp/issues/3072

---

**To resume**: Review this file, complete the browser DevTools investigation, then continue with the implementation.
