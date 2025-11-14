import factory


class CertificateDataFactory(factory.django.DjangoModelFactory):
    """Factory for CertificateData."""

    class Meta:  # noqa: D106
        model = "metis.CertificateData"
