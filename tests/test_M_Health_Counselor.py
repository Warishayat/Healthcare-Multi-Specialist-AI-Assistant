import os
import builtins
import tempfile
import unittest
from unittest import mock

# Import the module under test
import Backend.M_Health_Counselor as mhc

class TestMentalHealthCounselor(unittest.TestCase):
    def setUp(self):
        # Patch the environment variable for GROQ_API_KEY
        self.patcher_env = mock.patch.dict(os.environ, {"GROQ_API_KEY": "test_key"})
        self.patcher_env.start()

        # Patch the ChatGroq class to avoid real API calls
        self.chat_patcher = mock.patch("Backend.M_Health_Counselor.ChatGroq")
        self.mock_chat_class = self.chat_patcher.start()
        self.mock_chat_instance = mock.Mock()
        self.mock_chat_class.return_value = self.mock_chat_instance

        # Prepare a fake response object
        self.fake_response = mock.Mock()
        self.fake_response.content = (
            "Mental Health Assessment: \"You seem stressed\"\n"
            "Recommendations:\n"
            "- Do exercise daily.\n"
            "- Don't skip meals.\n"
        )
        self.mock_chat_instance.invoke.return_value = self.fake_response

    def tearDown(self):
        self.patcher_env.stop()
        self.chat_patcher.stop()

    def test_normal_case_returns_expected_format(self):
        """Test that the function returns a string containing the expected sections."""
        result = mhc.Mental_Health_counselor(
            mood_desc="Feeling anxious",
            sleep_quality=5,
            stress_level=8,
        )
        self.assertIn("Mental Health Assessment", result)
        self.assertIn("Recommendations", result)
        self.assertIn("- Do exercise daily.", result)

    def test_edge_case_sleep_and_stress_bounds(self):
        """Test that extreme values are handled and passed to the model."""
        # Use extreme values
        mhc.Mental_Health_counselor(
            mood_desc="Calm",
            sleep_quality=1,
            stress_level=10,
        )
        # Verify that the user message contains the exact values
        expected_user_msg = (
            'Mood description: "Calm"\n'
            "    Sleep quality (1-10): 1\n"
            "    Stress level (1-10): 10\n"
        )
        # The invoke method receives a list of messages; the second is HumanMessage
        human_msg = self.mock_chat_instance.invoke.call_args[0][0][1]
        self.assertEqual(human_msg.content.strip(), expected_user_msg.strip())

    def test_download_mental_plan_writes_pdf(self):
        """Test that Download_Mental_plan writes a PDF file and calls pisa correctly."""
        # Patch markdown2.markdown to return simple HTML
        with mock.patch("Backend.M_Health_Counselor.markdown2.markdown", return_value="<p>Test</p>"):
            # Patch pisa.CreatePDF to simulate success
            with mock.patch("Backend.M_Health_Counselor.pisa.CreatePDF") as mock_create_pdf:
                mock_create_pdf.return_value.err = False

                # Use a temporary file name
                with tempfile.NamedTemporaryFile(delete=False) as tmp:
                    file_name = tmp.name

                mhc.Download_Mental_plan("Some *markdown*", file_name=file_name)

                # Ensure CreatePDF was called with the correct HTML and file handle
                mock_create_pdf.assert_called_once()
                args, kwargs = mock_create_pdf.call_args
                self.assertIn("<p>Test</p>", args[0])  # HTML content
                self.assertTrue(isinstance(args[1], builtins.open))  # dest is a file object

                # Clean up the temp file
                os.remove(file_name)

    def test_download_mental_plan_error_handling(self):
        """Test that an error during PDF creation is reported."""
        with mock.patch("Backend.M_Health_Counselor.markdown2.markdown", return_value="<p>Test</p>"):
            with mock.patch("Backend.M_Health_Counselor.pisa.CreatePDF") as mock_create_pdf:
                mock_create_pdf.return_value.err = True

                with mock.patch("builtins.print") as mock_print:
                    mhc.Download_Mental_plan("Some *markdown*")
                    mock_print.assert_any_call("Error: PDF generation failed.")


if __name__ == "__main__":
    unittest.main()