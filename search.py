from types import SimpleNamespace
from carimer import Client, SearchQuery


def search(keyword, args=None, sites=None, maximum_page=1):
    results = []

    with Client() as client:
        page = client.search(SearchQuery(keyword))

        for item in page.items:
            results.append(
                SimpleNamespace(
                    id=item.id,
                    productName=item.name,
                    price=item.price,
                    productURL=f"https://jp.mercari.com/item/{item.id}"
                )
            )

    return results
