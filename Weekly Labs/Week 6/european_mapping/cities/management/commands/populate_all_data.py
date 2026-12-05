from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Populate all data: cities and regions'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='Clear existing data before loading')

    def handle(self, *args, **options):
        self.stdout.write('Loading cities...')
        call_command('populate_cities', clear=options['clear'])

        self.stdout.write('Loading regions...')
        call_command('populate_regions', clear=options['clear'])

        self.stdout.write(self.style.SUCCESS('All data loaded successfully'))
