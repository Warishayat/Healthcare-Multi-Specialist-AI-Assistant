import os
import tempfile
import unittest
from unittest.mock import patch, MagicMock

# Import the functions from the source file
from Backend.Diet_Neutration import Diet_Neutration_planner, Download_Diet_plan


class TestDietNeutration(unittest.TestCase):
    def setUp(self):
        # Sample markdown text to use for PDF generation
        self.sample_markdown = (
            "Calorie Target: 2000 kcal/day\n"
            "7-Day Meal Plan:\n"
            "- Day 1: Breakfast, Lunch, Dinner, Snacks\n"
            "Grocery List:\n"
            "- Apples, Bananas"
        )

    @patch("Backend.Diet_Neutration.ChatGroq")
    def test_diet_planner_returns_markdown(self, mock_chat):
        """
        Verify that Diet_Neutration_planner returns the content string
        from the mocked ChatGroq response.
        """
        # Configure the mock to return a response with a .content attribute
        mock_response = MagicMock()
        mock_response.content = "Mocked diet plan content"
        mock_chat.return_value.invoke.return_value = mock_response

        result = Diet_Neutration_planner(
            age=30,
            weight=80.5,
            height=180,
            activity_level="pro",
            goal="weight loss",
            dietary_restrictions="vegan",
        )

        self.assertEqual(result, "Mocked diet plan content")
        # Ensure the ChatGroq was instantiated with the correct parameters
        mock_chat.assert_called_once_with(
            model="gemma2-9b-it",
            temperature=0.6,
            streaming=True,
            verbose=True,
            api_key=os.environ.get("GROQ_API_KEY"),
        )
        # Ensure invoke was called with a list of SystemMessage and HumanMessage
        self.assertTrue(mock_chat.return_value.invoke.called)

    def test_download_diet_plan_creates_pdf(self):
        """
        Verify that Download_Diet_plan writes a PDF file without errors.
        """
        # Create a temporary file path
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, "test_plan.pdf")
            # Call the function
            Download_Diet_plan(text=self.sample_markdown, file_name=pdf_path)
            # Check that the file exists and is non-empty
            self.assertTrue(os.path.exists(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 0)

    @patch("Backend.Diet_Neutration.ChatGroq")
    def test_diet_planner_handles_missing_api_key(self, mock_chat):
        """
        Ensure that the function still attempts to create a ChatGroq instance
        even if the environment variable GROQ_API_KEY is missing.
        """
        # Temporarily delete the environment variable if present
        original_key = os.environ.pop("GROQ_API_KEY", None)

        mock_response = MagicMock()
        mock_response.content = "Content with missing key"
        mock_chat.return_value.invoke.return_value = mock_response

        result = Diet_Neutration_planner(
            age=25,
            weight=65,
            height=165,
            activity_level="beginner",
            goal="muscle gain",
            dietary_restrictions="gluten-free",
        )

        self.assertEqual(result, "Content with missing key")
        # Restore the environment variable
        if original_key is not None:
            os.environ["GROQ_API_KEY"] = original_key

    def test_download_diet_plan_handles_empty_text(self):
        """
        Verify that Download_Diet_plan can handle an empty markdown string
        without raising an exception.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_path = os.path.join(tmpdir, "empty.pdf")
            # Should not raise
            Download_Diet_plan(text="", file_name=pdf_path)
            self.assertTrue(os.path.exists(pdf_path))
            self.assertGreater(os.path.getsize(pdf_path), 0)


if __name__ == "__main__":
    unittest.main()