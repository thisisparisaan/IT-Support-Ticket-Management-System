from django.db import migrations


CATEGORIES = [
    (
        'Hardware & Equipment',
        'Computers, monitors, accessories, and other physical equipment.',
    ),
    (
        'Software & Applications',
        'Application installation, errors, updates, and usage problems.',
    ),
    (
        'Network & Wi-Fi',
        'Internet, office network, Wi-Fi, VPN, and connection problems.',
    ),
    (
        'Email & Calendar',
        'Email access, delivery, setup, and calendar issues.',
    ),
    (
        'Accounts & Access',
        'Account setup, passwords, sign-in, permissions, and multi-factor access.',
    ),
    (
        'Printers & Peripherals',
        'Printers, scanners, docks, keyboards, and other peripherals.',
    ),
    (
        'Mobile Devices & Telephony',
        'Work phones, mobile devices, and calling or voicemail issues.',
    ),
    (
        'Security & Phishing',
        'Suspicious messages, suspected security incidents, and security tools.',
    ),
    (
        'Files & Data Storage',
        'Shared files, storage, backups, and data recovery.',
    ),
    (
        'New Employee Setup',
        'Equipment, accounts, and access for new employees.',
    ),
    (
        'Business Systems',
        'Company-specific systems such as finance, HR, or CRM applications.',
    ),
    (
        'Other / General Support',
        'Any IT issue that does not fit another category.',
    ),
]


def seed_categories(apps, schema_editor):
    Category = apps.get_model('tickets', 'Category')
    database = schema_editor.connection.alias

    for name, description in CATEGORIES:
        category, created = Category.objects.using(database).get_or_create(
            name=name,
            defaults={'description': description, 'is_active': True},
        )
        if not created and not category.is_active:
            category.is_active = True
            category.save(using=database, update_fields=['is_active'])


class Migration(migrations.Migration):

    dependencies = [
        ('tickets', '0002_alter_category_is_active'),
    ]

    operations = [
        migrations.RunPython(seed_categories, migrations.RunPython.noop),
    ]