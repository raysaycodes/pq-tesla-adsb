from django.db import models


class Run(models.Model):
    """A user-requested simulation run (params + result), kept minimal."""

    params = models.JSONField()
    result_json = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
