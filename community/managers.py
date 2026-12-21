from django.contrib.auth.base_user import BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **fields):
        user = self.model(email=email, **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **fields):
        return self.create_user(
            email, password, is_staff=True, is_superuser=True, **fields
        )


class ProjectQuerySet(models.QuerySet):
    def with_participant_count(self):
        return self.annotate(participant_count=models.Count('participants')).order_by(
            *self.model._meta.ordering
        )
