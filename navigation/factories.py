import factory

from users.models import User

from .models import MenuItem, MenuSection


class MenuSectionFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MenuSection

    subheader = factory.Sequence(lambda n: f"Section {n}")
    order = factory.Sequence(lambda n: n)


class MenuItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = MenuItem

    section = factory.SubFactory(MenuSectionFactory)
    parent = None
    title = factory.Sequence(lambda n: f"Item {n}")
    path = factory.Sequence(lambda n: f"/item-{n}")
    icon = "wallet"
    order = factory.Sequence(lambda n: n)
    visible_to_roles = factory.LazyFunction(
        lambda: [User.Role.ADMIN.value, User.Role.USER.value]
    )
