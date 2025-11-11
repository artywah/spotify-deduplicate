import spotipy
from spotipy.oauth2 import SpotifyOAuth
import sys

# --- Your credentials ---
CLIENT_ID = "YOUR_CLIENT_ID"
CLIENT_SECRET = "YOUR_CLIENT_SECRET"
REDIRECT_URI = "http://127.0.0.1:8888/callback"

# --- The permissions your script needs ---
SCOPES = "playlist-read-private playlist-modify-private playlist-modify-public"

def get_spotify_client():
    """Handles authentication and returns a Spotify client."""
    
    auth_manager = SpotifyOAuth(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        redirect_uri=REDIRECT_URI,
        scope=SCOPES,
        cache_path=".spotifycache"  # Will re-use your existing login
    )
    
    try:
        sp = spotipy.Spotify(auth_manager=auth_manager)
        
        # Test the connection
        user = sp.current_user()
        print(f"Authenticated as: {user['display_name']}")
        return sp
        
    except spotipy.oauth2.SpotifyOauthError as e:
        print(f"Error authenticating: {e}")
        print("Please check your CLIENT_ID, CLIENT_SECRET, and REDIRECT_URI.")
        sys.exit(1)
    except Exception as e:
        print(f"Failed to connect. Error: {e}")
        sys.exit(1)

def deduplicate_playlist(sp, playlist_id):
    """Fetches all tracks and removes duplicates."""
    
    print("Fetching all tracks from playlist...")
    print("(This may take a moment for large playlists)")
    
    all_items = []
    
    # 1. Get ALL tracks, handling pagination
    results = sp.playlist_tracks(playlist_id)
    while results:
        all_items.extend(results['items'])
        results = sp.next(results) if results['next'] else None
        
    print(f"\nPlaylist has {len(all_items)} total tracks. Checking for duplicates...")

    seen_tracks = set()
    tracks_to_remove = []

    # 2. Iterate through all tracks and find duplicates
    for item in reversed(all_items):
        track = item['track']
        
        # Handle cases where track might be None (e.g., deleted)
        if not track:
            continue
            
        track_name = track['name']
        artist_name = track['artists'][0]['name'] # Get the primary artist
        
        unique_key = f"{track_name.lower()}::{artist_name.lower()}"
        
        if unique_key in seen_tracks:
            # This is a duplicate!
            
            # --- THIS IS THE NEW CODE ---
            # Check if the track is a local file. API cannot remove local files.
            if track['is_local']:
                print(f"  -> Found duplicate local file: '{track_name}'. Cannot be removed by API. Skipping.")
            else:
                print(f"  -> Found duplicate: '{track_name}' by '{artist_name}'")
                tracks_to_remove.append(track['uri'])
            # --- END OF NEW CODE ---
                
        else:
            # First time seeing this track, add it to our set
            seen_tracks.add(unique_key)
            
    # 3. Remove the tracks if any were found
    if not tracks_to_remove:
        print("No duplicates found!")
        return

    print(f"\nFound {len(tracks_to_remove)} API-removable duplicates. Removing them now...")

    # The API only allows removing 100 tracks at a time
    for i in range(0, len(tracks_to_remove), 100):
        batch = tracks_to_remove[i:i+100]
        try:
            sp.playlist_remove_all_occurrences_of_items(playlist_id, batch)
            print(f"  -> Removed batch {i//100 + 1}")
        except Exception as e:
            print(f"  -> Error removing batch: {e}")
            
    print("\nProcess complete! All removable duplicates have been processed.")

# --- Main script ---
if __name__ == "__main__":
    sp = get_spotify_client()
    
    if sp:
        playlist_url = input("\nEnter your Spotify Playlist URL (or just the ID): ")
        
        try:
            playlist_id = playlist_url.split('/')[-1].split('?')[0]
            playlist_info = sp.playlist(playlist_id, fields='name')
            print(f"Successfully loaded playlist: '{playlist_info['name']}'")
        except Exception:
            print("Error: Could not find that playlist. Please check the URL/ID.")
            sys.exit(1)
            
        deduplicate_playlist(sp, playlist_id)