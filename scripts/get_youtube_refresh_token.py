"""
RUN THIS ONCE ON YOUR OWN COMPUTER (not in GitHub Actions) to generate the
YT_REFRESH_TOKEN secret. It opens a browser, you sign in and approve, and it
prints the refresh token to save as a GitHub secret.

Before running:
  1. Go to https://console.cloud.google.com/ -> create a project.
  2. Enable "YouTube Data API v3".
  3. Create OAuth 2.0 Client ID credentials, type "Desktop app".
  4. pip install google-auth-oauthlib
  5. Download the client secret JSON and point CLIENT_SECRETS_FILE at it.

Usage: python get_youtube_refresh_token.py path/to/client_secret.json
"""
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main(client_secrets_file: str):
    flow = InstalledAppFlow.from_client_secrets_file(client_secrets_file, SCOPES)
    creds = flow.run_local_server(port=0)
    print("\n=== Save these as GitHub repo secrets ===")
    print("YT_CLIENT_ID     =", creds.client_id)
    print("YT_CLIENT_SECRET =", creds.client_secret)
    print("YT_REFRESH_TOKEN =", creds.refresh_token)


if __name__ == "__main__":
    main(sys.argv[1])
