from app.config import load_profile


def test_profile_loads():
    profile = load_profile()
    assert "candidate" in profile
    assert "preferences" in profile
    assert profile["preferences"]["roles"]
