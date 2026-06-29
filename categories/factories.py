import factory

from users.factories import UserFactory

from .models import Category


class CategoryFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Category

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Categoría {n}")
    kind = Category.Kind.EXPENSE
    icon = "wallet"
    color = "#888888"
