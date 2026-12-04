from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase
from unittest.mock import patch

from apps.accounts.models import User
from apps.ai_studio.models import AIJob
from apps.pricing.models import Plan, UserPlan


PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    b"\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
    b"\x00\x00\x00\x0bIDATx\x9cc\x00\x02\x00\x00\x05\x00\x01"
    b"\xa5\xf6E\x40\x00\x00\x00\x00IEND\xaeB`\x82"
)


class AIJobAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="campaign-user@example.com",
            full_name="Campaign User",
            password="S0mething-Strong!42",
        )
        self.other_user = User.objects.create_user(
            email="other-user@example.com",
            full_name="Other User",
            password="S0mething-Strong!42",
        )
        self.free_plan = Plan.objects.create(
            name="Free Trial",
            plan_type=Plan.FREE,
            campaigns_per_month=2,
        )
        self.user_plan = UserPlan.objects.create(user=self.user, plan=self.free_plan)

    def upload(self):
        return SimpleUploadedFile("product.png", PNG_BYTES, content_type="image/png")

    def test_generation_requires_authentication(self):
        response = self.client.post(reverse("generate"), {"image": self.upload()}, format="multipart")
        self.assertEqual(response.status_code, 401)

    def test_generation_requires_an_image(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("generate"), {}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"], "Image required")

    def test_generation_requires_an_existing_plan(self):
        self.user_plan.delete()
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("generate"), {"image": self.upload()}, format="multipart")
        self.assertEqual(response.status_code, 404)

    def test_generation_denies_exhausted_entitlement(self):
        self.user_plan.campaigns_used = 2
        self.user_plan.save(update_fields=["campaigns_used"])
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("generate"), {"image": self.upload()}, format="multipart")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(AIJob.objects.count(), 0)

    @patch("apps.ai_studio.views.enqueue_ai_job")
    def test_generation_queues_job_without_consuming_usage(self, enqueue):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("generate"), {"image": self.upload()}, format="multipart")
        self.assertEqual(response.status_code, 202)
        job = AIJob.objects.get(id=response.data["job_id"])
        self.assertEqual(job.user, self.user)
        enqueue.assert_called_once_with(str(job.id))
        self.user_plan.refresh_from_db()
        self.assertEqual(self.user_plan.campaigns_used, 0)

    @patch("apps.ai_studio.views.enqueue_ai_job", side_effect=RuntimeError("queue unavailable"))
    def test_queue_failure_marks_job_failed_without_charging_user(self, enqueue):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(reverse("generate"), {"image": self.upload()}, format="multipart")
        self.assertEqual(response.status_code, 500)
        job = AIJob.objects.get(user=self.user)
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.stage, "queue_failed")
        self.user_plan.refresh_from_db()
        self.assertEqual(self.user_plan.campaigns_used, 0)

    def test_user_cannot_poll_another_users_job(self):
        job = AIJob.objects.create(user=self.other_user, image=self.upload(), status="processing")
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("job-status", kwargs={"job_id": job.id}))
        self.assertEqual(response.status_code, 404)

    def test_owner_can_poll_job_status(self):
        job = AIJob.objects.create(user=self.user, image=self.upload(), status="processing")
        self.client.force_authenticate(user=self.user)
        response = self.client.get(reverse("job-status", kwargs={"job_id": job.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "processing")
