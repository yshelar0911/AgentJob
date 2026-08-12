from app.adapters.naukri import NaukriAdapter


def test_search_url():
    url = NaukriAdapter.search_url("Java Backend Developer", "Pune")
    assert url == "https://www.naukri.com/java-backend-developer-jobs-in-pune"


def test_external_id_is_stable():
    first = NaukriAdapter.external_id("Acme", "Java Developer", "https://example.com/job")
    second = NaukriAdapter.external_id("Acme", "Java Developer", "https://example.com/job")
    assert first == second
    assert len(first) == 64
