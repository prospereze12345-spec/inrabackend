from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.pricing.models import Plan, UserPlan
from apps.pricing.services.entitlement import consume_generation, get_entitlement


class EntitlementServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="plan-user@example.com",
            full_name="Plan User",
            password="S0mething-Strong!42",
        )
        self.free_plan = Plan.objects.create(
            name="Free Trial",
            plan_type=Plan.FREE,
            campaigns_per_month=2,
        )
        self.pro_plan = Plan.objects.create(
            name="Pro",
            plan_type=Plan.PRO,
            daily_limit=3,
        )

    def make_user_plan(self, plan=None, **overrides):
        values = {"user": self.user, "plan": plan or self.free_plan}
        values.update(overrides)
        return UserPlan.objects.create(**values)

    def test_free_entitlement_check_does_not_consume_usage(self):
        user_plan = self.make_user_plan(campaigns_used=1)
        result = get_entitlement(user_plan)
        self.assertTrue(result["can_generate"])
        self.assertEqual(result["remaining"], 1)
        self.assertEqual(result["source"], "free")
        user_plan.refresh_from_db()
        self.assertEqual(user_plan.campaigns_used, 1)

    def test_free_entitlement_denies_when_allowance_is_exhausted(self):
        result = get_entitlement(self.make_user_plan(campaigns_used=2))
        self.assertFalse(result["can_generate"])
        self.assertEqual(result["remaining"], 0)

    def test_successful_free_generation_consumes_one_campaign(self):
        user_plan = self.make_user_plan()
        result = consume_generation(user_plan, source="free")
        self.assertTrue(result["can_generate"])
        self.assertEqual(result["remaining"], 1)
        user_plan.refresh_from_db()
        self.assertEqual(user_plan.campaigns_used, 1)

    def test_payg_credits_are_used_before_free_allowance(self):
        user_plan = self.make_user_plan(payg_credits=2, campaigns_used=2)
        result = get_entitlement(user_plan)
        self.assertEqual(result["source"], "payg")
        consumed = consume_generation(user_plan)
        self.assertEqual(consumed["source"], "payg")
        user_plan.refresh_from_db()
        self.assertEqual(user_plan.payg_credits, 1)
        self.assertEqual(user_plan.campaigns_used, 2)

    def test_live_pro_uses_daily_limit_without_spending_payg(self):
        today = timezone.now().date()
        user_plan = self.make_user_plan(
            plan=self.pro_plan,
            payg_credits=4,
            daily_generation_count=2,
            last_generation_date=today,
        )
        result = get_entitlement(user_plan)
        self.assertTrue(result["can_generate"])
        self.assertEqual(result["remaining"], 1)
        self.assertEqual(result["source"], "pro")

    def test_pro_daily_limit_resets_on_a_new_day(self):
        yesterday = timezone.now().date() - timedelta(days=1)
        result = get_entitlement(
            self.make_user_plan(
                plan=self.pro_plan,
                daily_generation_count=3,
                last_generation_date=yesterday,
            )
        )
        self.assertTrue(result["can_generate"])
        self.assertEqual(result["remaining"], 3)

    def test_inactive_plan_has_no_entitlement(self):
        result = get_entitlement(self.make_user_plan(is_active=False, payg_credits=5))
        self.assertFalse(result["can_generate"])
        self.assertEqual(result["remaining"], 0)
