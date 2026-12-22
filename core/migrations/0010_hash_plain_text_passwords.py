from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations


def hash_passwords(apps, schema_editor):
    """Hash passwords saved as plain text before hashing was added."""
    User = apps.get_model("core", "User")
    for user in User.objects.all():
        try:
            identify_hasher(user.Password)
        except ValueError:
            user.Password = make_password(user.Password)
            user.save(update_fields=["Password"])


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0009_alter_ride_driverid"),
    ]

    operations = [
        # Hashing cannot be undone, so going back leaves the hashes in place.
        migrations.RunPython(hash_passwords, migrations.RunPython.noop),
    ]
