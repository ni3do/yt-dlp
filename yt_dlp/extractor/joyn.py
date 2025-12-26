import base64
import hashlib
import json
import uuid

from .common import InfoExtractor
from ..utils import (
    ExtractorError,
    int_or_none,
    traverse_obj,
    unified_timestamp,
    url_or_none,
)


class JoynIE(InfoExtractor):
    IE_NAME = 'joyn'
    IE_DESC = 'Joyn (joyn.de, joyn.ch)'

    # Matches both joyn.de and joyn.ch URLs
    # Pattern: /play/serien/[series-slug]/[episode-slug] or /play/filme/[movie-slug]
    _VALID_URL = r'https?://(?:www\.)?joyn\.(?P<domain>de|ch)/play/(?P<type>serien|filme)/(?P<id>[^/?#]+(?:/[^/?#]+)?)'

    _GEO_BYPASS = False
    _GEO_COUNTRIES = ['DE', 'AT', 'CH']

    _TESTS = [{
        'url': 'https://www.joyn.ch/play/serien/das-grosse-backen/12-8-elegant-und-opulent-im-finale',
        'info_dict': {
            'id': 'a_p55h86z6y2r',
            'ext': 'mp4',
            'title': 'Elegant und opulent im Finale',
            'series': 'Das große Backen',
            'season_number': 12,
            'episode_number': 8,
        },
        'params': {
            'skip_download': True,  # DRM protected
        },
    }]

    # API Configuration
    _AUTH_URL = 'https://auth.joyn.de/auth/anonymous'
    _GRAPHQL_URL = 'https://api.joyn.de/graphql'
    _ENTITLEMENT_URL = 'https://entitlements-service-alb.prd.platform.s.joyn.de/api/user/entitlement-token'
    _PLAYBACK_API_URL = 'https://api.vod-prd.s.joyn.de/v1'

    # Hardcoded API key (extracted from Joyn website JS)
    _API_KEY = '1ec991118fe49ca44c185ee6a86354ef'

    # Signature key for playlist requests (base64 encoded)
    _SIGNATURE_KEY = (
        'MzU0MzM3MzgzMzM4MzMzNjM1NDMzNzM4MzYzNDM2MzYzNTQzMz'
        'czODM2MzYzMzM4MzIzNjM1NDMzNzM4MzMzMDM2MzQzNTM5MzU0'
        'MzM3MzgzMzM5MzMzNTMyMzQzNTQzMzczODM2MzUzMzM5MzU0Mz'
        'M3MzgzMzM4MzMzMjMzNDYzNTQzMzczODM2MzYzMzMzMzM0NDMz'
        'NDIzNTQzMzczODMzMzgzNjM2MzMzNQ=='
    )

    _ACCESS_TOKEN = None
    _CLIENT_ID = None

    def _get_country_code(self, domain):
        """Map domain to country code"""
        return {'de': 'DE', 'ch': 'CH'}.get(domain, 'DE')

    def _real_initialize(self):
        """Called once before processing any URLs - used for authentication"""
        if self._ACCESS_TOKEN:
            return

        # Generate client ID for this session
        self._CLIENT_ID = uuid.uuid4().hex

        # Get anonymous access token
        auth_response = self._download_json(
            self._AUTH_URL,
            None, note='Obtaining anonymous access token',
            headers={
                'Content-Type': 'application/json',
                'Joyn-Country': 'DE',
                'Joyn-Distribution-Tenant': 'JOYN_DE',
            },
            data=json.dumps({
                'client_id': self._CLIENT_ID,
                'client_name': 'web',
            }).encode())

        self._ACCESS_TOKEN = traverse_obj(auth_response, ('access_token', {str}))
        if not self._ACCESS_TOKEN:
            raise ExtractorError('Unable to obtain access token')

    def _get_entitlement_token(self, video_id, country_code):
        """Get entitlement token for video playback"""
        try:
            response = self._download_json(
                self._ENTITLEMENT_URL,
                video_id, note='Obtaining entitlement token',
                headers={
                    'Authorization': f'Bearer {self._ACCESS_TOKEN}',
                    'x-api-key': self._API_KEY,
                    'Content-Type': 'application/json',
                    'Joyn-Country': country_code,
                },
                data=json.dumps({
                    'content_id': video_id,
                    'content_type': 'VOD',
                }).encode())

            return traverse_obj(response, ('entitlement_token', {str}))
        except ExtractorError as e:
            error_data = e.cause and isinstance(e.cause.read(), bytes) and e.cause.read()
            if error_data:
                error_json = self._parse_json(error_data.decode(), video_id, fatal=False)
                error_code = traverse_obj(error_json, ('code', {str}))

                if error_code == 'ENT_PINRequired':
                    self.raise_login_required('This video requires a parental control PIN')
                elif error_code == 'ENT_RVOD_Playback_Restricted':
                    self.raise_geo_restricted(countries=self._GEO_COUNTRIES)
                elif error_code in ('INVALID_JWT', 'ENT_AssetNotFound'):
                    raise ExtractorError(f'Video unavailable: {error_code}', expected=True)
            raise

    def _calculate_signature(self, payload, entitlement_token):
        """Calculate signature for playlist request"""
        # Decode the signature key
        decoded_key = base64.b64decode(self._SIGNATURE_KEY).decode('utf-8')

        # Encode payload and build signature string
        encoded_payload = base64.b64encode(json.dumps(payload).encode()).decode()
        signature_input = f'{encoded_payload},{entitlement_token}{decoded_key}'

        # Calculate SHA1 hash
        return hashlib.sha1(signature_input.encode('utf-8')).hexdigest()

    def _get_playlist(self, video_id, entitlement_token):
        """Get video playlist/manifest URL"""
        payload = {
            'manufacturer': 'unknown',
            'platform': 'browser',
            'maxSecurityLevel': 1,
            'model': 'unknown',
            'protectionSystem': 'widevine',
            'streamingFormat': 'dash',
            'enableSubtitles': True,
            'maxResolution': 1080,
            'version': 'v1',
        }

        signature = self._calculate_signature(payload, entitlement_token)

        return self._download_json(
            f'{self._PLAYBACK_API_URL}/asset/{video_id}/playlist',
            video_id, note='Downloading playlist',
            query={'signature': signature},
            headers={
                'Authorization': f'Bearer {entitlement_token}',
                'Content-Type': 'application/json',
            },
            data=json.dumps(payload).encode())

    def _real_extract(self, url):
        mobj = self._match_valid_url(url)
        domain = mobj.group('domain')
        video_type = mobj.group('type')
        url_id = mobj.group('id')

        country_code = self._get_country_code(domain)

        # Download webpage to extract video ID from embedded JSON
        webpage = self._download_webpage(url, url_id)

        # Extract video ID from Next.js data
        nextjs_data = self._search_nextjs_data(webpage, url_id, default={})

        # Find video ID - it's usually under props.pageProps with a nested 'video' object
        video_id = traverse_obj(
            nextjs_data,
            ('props', 'pageProps', ..., 'video', 'id', {str}),
            ('props', 'pageProps', 'page', ..., 'video', 'id', {str}),
            get_all=False,
        )

        if not video_id:
            # Fallback: try to extract from page source
            video_id = self._search_regex(
                r'["\']id["\']\s*:\s*["\']([a-z0-9_]+)["\']',
                webpage, 'video id', default=None,
            )

        if not video_id:
            raise ExtractorError('Unable to extract video ID')

        # Extract metadata from the page
        info = {
            'id': video_id,
            'title': self._og_search_title(webpage, default=None),
            'description': self._og_search_description(webpage, default=None),
            'thumbnail': self._og_search_thumbnail(webpage, default=None),
        }

        # Try to extract additional metadata from Next.js data
        page_data = traverse_obj(nextjs_data, ('props', 'pageProps', 'page', {dict})) or {}

        # For episodes
        if video_type == 'serien':
            info.update({
                'series': traverse_obj(page_data, ('show', 'title', {str})),
                'season_number': traverse_obj(page_data, ('episode', 'seasonNumber', {int_or_none})),
                'episode_number': traverse_obj(page_data, ('episode', 'episodeNumber', {int_or_none})),
                'episode': traverse_obj(page_data, ('episode', 'title', {str})),
            })

        # Duration
        info['duration'] = traverse_obj(page_data, (
            ('episode', 'movie'), 'video', 'duration', {int_or_none}),
            get_all=False,
        )

        # Get entitlement token
        entitlement_token = self._get_entitlement_token(video_id, country_code)
        if not entitlement_token:
            raise ExtractorError('Unable to obtain entitlement token')

        # Get playlist/manifest
        playlist_data = self._get_playlist(video_id, entitlement_token)

        manifest_url = traverse_obj(playlist_data, ('manifestUrl', {url_or_none}))
        license_url = traverse_obj(playlist_data, ('licenseUrl', {url_or_none}))

        if not manifest_url:
            raise ExtractorError('Unable to extract manifest URL')

        # Check for DRM
        drm_system = traverse_obj(playlist_data, ('drm', {str}))
        if drm_system and not self.get_param('allow_unplayable_formats'):
            self.report_drm(video_id)

        # Extract formats from DASH manifest
        formats = self._extract_mpd_formats(
            manifest_url, video_id, mpd_id='dash', fatal=False)

        # Add DRM info to formats if license URL is present
        if license_url and formats:
            for fmt in formats:
                fmt['has_drm'] = True

        info['formats'] = formats
        return info
