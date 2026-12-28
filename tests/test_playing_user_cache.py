from types import SimpleNamespace

from plex_auto_languages.alerts.playing import PlexPlaying


def _plex(session_users):
    """A server double whose sessions say which user is on which client right now."""
    calls = []
    cache = SimpleNamespace(user_clients={}, session_states={}, default_streams={})
    plex = SimpleNamespace(
        cache=cache,
        calls=calls,
        get_user_from_client_identifier=lambda client: session_users.get(client, (None, None)),
        # Not an Episode: everything played here is a movie.
        get_plex_instance_of_user=lambda user_id: SimpleNamespace(
            fetch_item=lambda key: calls.append((user_id, key)) or object()
        ),
    )
    return plex


def _playing(state, key="/library/metadata/1", client="client-1", session="1"):
    return PlexPlaying({"clientIdentifier": client, "key": key, "sessionKey": session, "state": state})


def test_stopped_non_episode_session_forgets_the_client_user():
    session_users = {"client-1": ("1", "alice")}
    plex = _plex(session_users)

    _playing("playing").process(plex)
    assert plex.cache.user_clients["client-1"][:2] == ("1", "alice")

    _playing("stopped").process(plex)
    assert "client-1" not in plex.cache.user_clients


def test_next_session_on_the_same_client_is_attributed_to_its_own_user():
    session_users = {"client-1": ("1", "alice")}
    plex = _plex(session_users)
    _playing("playing").process(plex)
    _playing("stopped").process(plex)

    # Another user starts a session on the same client.
    session_users["client-1"] = ("2", "bob")
    _playing("playing", key="/library/metadata/2", session="2").process(plex)

    assert plex.calls[-1] == ("2", "/library/metadata/2")
    assert plex.cache.user_clients["client-1"][:2] == ("2", "bob")
