from saturday import Saturday


def test_printing_the_client_shows_no_credential():
    """The client, its resources and its HTTP headers print without the API
    key or the bearer token."""
    client = Saturday(api_key="sk_test_SECRET", bearer_token="eyJ.SECRET.token")
    try:
        for printed in (repr(client), str(client), repr(client.nutrition), repr(client._client), repr(client._client.headers)):
            assert "SECRET" not in printed
    finally:
        client.close()
