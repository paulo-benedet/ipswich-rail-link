from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Station',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('code', models.CharField(max_length=3, unique=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Departure',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('leaves_at', models.DateTimeField()),
                ('arrives_at', models.DateTimeField()),
                ('fare', models.DecimalField(decimal_places=2, max_digits=6)),
                ('capacity', models.PositiveIntegerField()),
                ('seats_booked', models.PositiveIntegerField(default=0, editable=False)),
                ('destination', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='arrivals', to='rail.station')),
                ('origin', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='departures', to='rail.station')),
            ],
            options={
                'ordering': ['leaves_at'],
            },
        ),
        migrations.CreateModel(
            name='Booking',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('reference', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('passenger', models.CharField(max_length=100)),
                ('fare', models.DecimalField(decimal_places=2, max_digits=6)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('cancelled_at', models.DateTimeField(blank=True, null=True)),
                ('account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('departure', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='rail.departure')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='departure',
            constraint=models.UniqueConstraint(fields=('origin', 'destination', 'leaves_at'), name='unique_departure'),
        ),
        migrations.AddConstraint(
            model_name='departure',
            constraint=models.CheckConstraint(check=models.Q(('origin', models.F('destination')), _negated=True), name='different_stations'),
        ),
        migrations.AddConstraint(
            model_name='departure',
            constraint=models.CheckConstraint(check=models.Q(('arrives_at__gt', models.F('leaves_at'))), name='arrival_after_departure'),
        ),
        migrations.AddConstraint(
            model_name='departure',
            constraint=models.CheckConstraint(check=models.Q(('capacity__gte', 1), ('seats_booked__lte', models.F('capacity'))), name='valid_seat_count'),
        ),
        migrations.AddConstraint(
            model_name='departure',
            constraint=models.CheckConstraint(check=models.Q(('fare__gte', 0)), name='nonnegative_fare'),
        ),
    ]
