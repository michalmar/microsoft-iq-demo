import unittest

from miq_demo.config import ConfigError, load_settings, verify_target


class ChatModelSelectionTest(unittest.TestCase):
    def test_chat_model_defaults_to_gpt_5_5(self):
        # gpt-6.1-sol failed karel-v4 with tool_user_error (docs/evidence/issue-13-run5); an ordinary stage
        # without MIQ_CHAT_MODEL must not move agents back onto it.
        self.assertEqual(load_settings({}).chat_model, "gpt-5.5")

    def test_gpt_6_1_sol_is_an_explicit_opt_in(self):
        self.assertEqual(load_settings({"MIQ_CHAT_MODEL": "gpt-6.1-sol"}).chat_model, "gpt-6.1-sol")

    def test_operator_can_switch_to_fallback_without_code_change(self):
        s = load_settings({"MIQ_CHAT_MODEL": "gpt-5.4-mini"})
        self.assertEqual(s.chat_model, "gpt-5.4-mini")

    def test_unknown_chat_model_is_rejected_with_allowed_list(self):
        with self.assertRaises(ConfigError) as ctx:
            load_settings({"MIQ_CHAT_MODEL": "gpt-4o"})
        self.assertIn("gpt-5.4-mini", str(ctx.exception))


class WebProviderSelectionTest(unittest.TestCase):
    def test_web_provider_defaults_to_bing_until_the_web_iq_key_step_is_done(self):
        self.assertEqual(load_settings({}).web_provider, "bing")

    def test_operator_can_switch_to_web_iq(self):
        self.assertEqual(load_settings({"WEB_PROVIDER": "webiq"}).web_provider, "webiq")

    def test_unknown_web_provider_is_rejected_with_allowed_list(self):
        with self.assertRaises(ConfigError) as ctx:
            load_settings({"WEB_PROVIDER": "google"})
        self.assertIn("webiq", str(ctx.exception))


DEMO_ACCOUNT = {
    "tenantId": "a7b1484c-f66a-496a-b1cf-35631a50396c",
    "id": "7bc68c68-f434-49ad-ab3e-b883ec39da86",
    "user": {"name": "admin@MngEnvMCAP372348.onmicrosoft.com", "type": "user"},
}


class TargetGuardTest(unittest.TestCase):
    def test_demo_tenant_subscription_and_admin_pass(self):
        verify_target(DEMO_ACCOUNT)

    def test_other_subscription_is_refused(self):
        other = dict(DEMO_ACCOUNT, id="a90550ee-2b3c-4802-acef-79472a9b6510")
        with self.assertRaisesRegex(ConfigError, "subscription"):
            verify_target(other)

    def test_other_tenant_is_refused(self):
        other = dict(DEMO_ACCOUNT, tenantId="72f988bf-86f1-41af-91ab-2d7cd011db47")
        with self.assertRaisesRegex(ConfigError, "tenant"):
            verify_target(other)

    def test_identity_outside_demo_domain_is_refused(self):
        other = dict(DEMO_ACCOUNT, user={"name": "someone@contoso.com", "type": "user"})
        with self.assertRaisesRegex(ConfigError, "identity"):
            verify_target(other)

    def test_expected_user_can_be_pinned(self):
        with self.assertRaisesRegex(ConfigError, "identity"):
            verify_target(DEMO_ACCOUNT, expected_user="jana.kralova@MngEnvMCAP372348.onmicrosoft.com")


class PinnedScopeTest(unittest.TestCase):
    def test_settings_expose_the_only_allowed_scope(self):
        s = load_settings({})
        self.assertEqual(s.subscription_id, "7bc68c68-f434-49ad-ab3e-b883ec39da86")
        self.assertEqual(s.resource_group, "rg-microsoft-iq-demo")
        self.assertEqual(s.location, "swedencentral")

    def test_azd_env_pointing_elsewhere_is_refused(self):
        for key, value in [
            ("AZURE_SUBSCRIPTION_ID", "a90550ee-2b3c-4802-acef-79472a9b6510"),
            ("AZURE_RESOURCE_GROUP", "rg-other"),
            ("AZURE_LOCATION", "westeurope"),
        ]:
            with self.subTest(key=key), self.assertRaisesRegex(ConfigError, key):
                load_settings({key: value})

    def test_azd_outputs_are_read(self):
        s = load_settings({"AZURE_AI_PROJECT_ENDPOINT": "https://x.services.ai.azure.com/api/projects/p",
                           "FABRIC_CAPACITY_NAME": "fcmiq"})
        self.assertEqual(s.project_endpoint, "https://x.services.ai.azure.com/api/projects/p")
        self.assertEqual(s.fabric_capacity_name, "fcmiq")


if __name__ == "__main__":
    unittest.main()
