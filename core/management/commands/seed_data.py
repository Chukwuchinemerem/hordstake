"""
Django management command to seed the database with default data.
Run: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import InvestmentPlan, SiteSettings, CryptoWallet, UserProfile


class Command(BaseCommand):
    help = 'Seeds the database with default investment plans, wallets, and settings'

    def handle(self, *args, **kwargs):
        self.stdout.write('🌱 Seeding Hordstake database...\n')

        # ── Site Settings ──
        settings, _ = SiteSettings.objects.get_or_create(pk=1)
        settings.site_name = 'Hordstake'
        settings.site_tagline = 'AI-Powered Staking & Investment Platform'
        settings.support_email = 'support@hordstake.com'
        settings.support_whatsapp = '+15794784529'
        settings.minimum_deposit = 50
        settings.minimum_withdrawal = 20
        settings.referral_bonus_percent = 5
        settings.hero_title = 'STAKE SMARTER WITH INTELLIGENCE'
        settings.hero_subtitle = (
            'An AI-assisted staking and investment platform — analytics, '
            'execution, and support aligned with serious investors and '
            'long-term wealth builders.'
        )
        settings.save()
        self.stdout.write(self.style.SUCCESS('✅ Site settings configured'))

        # ── Crypto Wallets ──
        wallet_data = [
            {
                'coin': 'BTC',
                'address': 'YOUR_BITCOIN_WALLET_ADDRESS_HERE',
                'network': 'Bitcoin Network',
            },
            {
                'coin': 'ETH',
                'address': 'YOUR_ETHEREUM_WALLET_ADDRESS_HERE',
                'network': 'Ethereum (ERC20)',
            },
            {
                'coin': 'TON',
                'address': 'YOUR_TON_WALLET_ADDRESS_HERE',
                'network': 'TON Network',
            },
            {
                'coin': 'USDT_TRC20',
                'address': 'YOUR_USDT_TRC20_WALLET_ADDRESS_HERE',
                'network': 'Tron (TRC20)',
            },
        ]
        for w in wallet_data:
            obj, created = CryptoWallet.objects.get_or_create(coin=w['coin'])
            if created or obj.address.startswith('YOUR_'):
                obj.address = w['address']
                obj.network = w['network']
                obj.is_active = True
                obj.save()
        self.stdout.write(self.style.SUCCESS('✅ Crypto wallets created (update addresses in Admin → Wallets)'))

        # ── Investment Plans ──
        plans = [
            {
                'name': 'Bronze Plan',
                'slug': 'bronze',
                'icon': '🥉',
                'description': 'Perfect entry-level plan for new stakers.',
                'daily_roi': 5.00,
                'duration_days': 7,
                'min_amount': 50,
                'max_amount': 999,
                'is_active': True,
                'is_featured': False,
                'order': 1,
            },
            {
                'name': 'Silver Plan',
                'slug': 'silver',
                'icon': '🥈',
                'description': 'Steady returns for growing portfolios.',
                'daily_roi': 8.00,
                'duration_days': 14,
                'min_amount': 1000,
                'max_amount': 4999,
                'is_active': True,
                'is_featured': False,
                'order': 2,
            },
            {
                'name': 'Gold Plan',
                'slug': 'gold',
                'icon': '🥇',
                'description': 'Our most popular plan — ideal for serious investors.',
                'daily_roi': 12.00,
                'duration_days': 21,
                'min_amount': 5000,
                'max_amount': 19999,
                'is_active': True,
                'is_featured': True,
                'order': 3,
            },
            {
                'name': 'Platinum Plan',
                'slug': 'platinum',
                'icon': '💎',
                'description': 'Premium staking for high-net-worth investors.',
                'daily_roi': 18.00,
                'duration_days': 30,
                'min_amount': 20000,
                'max_amount': 49999,
                'is_active': True,
                'is_featured': False,
                'order': 4,
            },
            {
                'name': 'Black Card',
                'slug': 'black-card',
                'icon': '🖤',
                'description': 'Exclusive VIP plan — maximum returns, unlimited ceiling.',
                'daily_roi': 25.00,
                'duration_days': 30,
                'min_amount': 50000,
                'max_amount': 999999,
                'is_active': True,
                'is_featured': False,
                'order': 5,
            },
        ]

        for p in plans:
            obj, created = InvestmentPlan.objects.get_or_create(slug=p['slug'])
            for k, v in p.items():
                setattr(obj, k, v)
            obj.save()
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'   {action}: {p["name"]} ({p["daily_roi"]}% daily)')

        self.stdout.write(self.style.SUCCESS('✅ Investment plans seeded'))

        # ── Superuser ──
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser(
                username='admin',
                email='admin@hordstake.com',
                password='Admin@12345',
            )
            UserProfile.objects.get_or_create(user=admin)
            self.stdout.write(self.style.SUCCESS(
                '✅ Superuser created — username: admin | password: Admin@12345'
            ))
            self.stdout.write(self.style.WARNING(
                '⚠️  CHANGE THE ADMIN PASSWORD IMMEDIATELY after first login!'
            ))
        else:
            self.stdout.write('   Admin user already exists — skipped')

        self.stdout.write('\n' + self.style.SUCCESS(
            '🎉 Database seeded successfully!\n'
            '   Next steps:\n'
            '   1. python manage.py runserver\n'
            '   2. Visit http://127.0.0.1:8000/admin-panel/wallets/ to set wallet addresses\n'
            '   3. Visit http://127.0.0.1:8000 to see your site\n'
        ))
