from mongoengine import *
from datetime import datetime

class Tenant(Document):
    tenant_id = IntField(required=True, unique=True)
    tenant_name = StringField(unique=True, required=True)
    created_at = DateTimeField(required=True, default=datetime.now())
    updated_at = DateTimeField(null=True)
    website = StringField(sparse=True)
    email = EmailField(sparse=True, null=True)
    status = StringField(default="active")
    closed_at = DateTimeField(null=True)
    located_country = StringField(regex=r"\A[A-Z]{2}\Z", null=True)
    parent_company = ReferenceField("self", null=True, reverse_delete_rule=DENY)

    def clean(self):
        seen_ids = {self.pk} if self.pk is not None else set()

        try:
            parent = self.parent_company
            while parent is not None:
                if parent.pk in seen_ids:
                    raise ValidationError(
                        "The parent company cannot create a circular tenant relationship."
                    )
                seen_ids.add(parent.pk)
                parent = parent.parent_company
        except DoesNotExist as error:
            raise ValidationError("The parent company does not exist.") from error
