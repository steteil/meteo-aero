from app import app


def test_page_accueil():
    client = app.test_client()

    reponse = client.get("/")

    assert reponse.status_code == 200