import pytest
from flask import url_for
from lbrc_flask.pytest.helpers import login
from lbrc_flask.security import add_user_to_role, get_admin_role


@pytest.fixture
def logged_in_admin(client, faker):
    admin = faker.user().get(save=True)
    add_user_to_role(admin, get_admin_role())
    return login(client, faker, admin)


def test__edit_user__shows_studies_by_role(client, faker, logged_in_admin):
    user = faker.user().get(save=True)
    owned = faker.study().get(save=True, owner=user, name="West")
    shared = faker.study().get(save=True, owner=user, collaborator=user, name="East & West")
    collaborating = faker.study().get(save=True, collaborator=user, name="North")
    faker.study().get(save=True, owner=logged_in_admin)

    url = url_for("user.edit_view", id=user.id)
    response = client.get(url)

    assert response.status_code == 200
    assert response.soup.select_one('form input[name="email"]')["value"] == user.email
    for section, studies in [
        ("owned_studies", [shared, owned]),
        ("collaborator_studies", [shared, collaborating]),
    ]:
        links = response.soup.select(f"#{section} a")
        assert [link.get_text(strip=True) for link in links] == [study.name for study in studies]
        assert [link["href"] for link in links] == [
            url_for("study.edit_view", id=study.id, url=url) for study in studies
        ]


def test__edit_user__no_studies(client, faker, logged_in_admin):
    user = faker.user().get(save=True)

    response = client.get(url_for("user.edit_view", id=user.id))

    assert response.status_code == 200
    assert response.soup.select_one("#owned_studies").get_text(strip=True) == "None"
    assert response.soup.select_one("#collaborator_studies").get_text(strip=True) == "None"


def test__edit_user__requires_admin(client, faker):
    user = login(client, faker)
    study = faker.study().get(save=True, owner=user)

    response = client.get(url_for("user.edit_view", id=user.id))

    assert response.status_code == 403
    assert study.name not in response.get_data(as_text=True)
