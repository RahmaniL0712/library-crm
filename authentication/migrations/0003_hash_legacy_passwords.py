from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations


def hash_legacy_passwords(apps, schema_editor):
    LibraryUser = apps.get_model('authentication', 'LibraryUser')
    database = schema_editor.connection.alias

    for user in LibraryUser.objects.using(database).all().iterator():
        password = user.password
        if not password:
            user.password = make_password(None)
        elif (
            password.startswith('!')
            and len(password) == 41
            and password[1:].isascii()
            and password[1:].isalnum()
        ):
            continue
        else:
            try:
                identify_hasher(password)
            except ValueError:
                user.password = make_password(password)
            else:
                continue

        user.save(using=database, update_fields=['password'])


class Migration(migrations.Migration):

    dependencies = [
        ('authentication', '0002_alter_libraryuser_address_and_more'),
    ]

    operations = [
        migrations.RunPython(hash_legacy_passwords, migrations.RunPython.noop),
    ]
