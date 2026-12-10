"""Part 2: the name parser. Pure, deterministic, offline."""
import unittest

from livescan import extract_names


class TestParseNames(unittest.TestCase):
    def test_p2_extract_names_formats(self):
        self.assertEqual(extract_names("1. Alpha Dental\n2) Beta Dental\n3. Gamma Dental"), ["Alpha Dental", "Beta Dental", "Gamma Dental"])
        self.assertEqual(extract_names("- Alpha Dental\n* Beta Dental\n• Gamma Dental"), ["Alpha Dental", "Beta Dental", "Gamma Dental"])
        self.assertEqual(extract_names("1. **Alpha Dental** - a family practice\n2. **Beta Dental**: open late"), ["Alpha Dental", "Beta Dental"])
        self.assertEqual(extract_names("Here are some:\n\n1. Alpha Dental (downtown)\n- **Beta Dental** (north)\n3. Gamma Dental: great"),
                         ["Alpha Dental", "Beta Dental", "Gamma Dental"])
        self.assertEqual(extract_names("**Top picks:**\n1. Alpha Dental"), ["Alpha Dental"])
        self.assertEqual(extract_names("1. Alpha Dental\n2. alpha dental\n3. **ALPHA DENTAL**"), ["Alpha Dental"])        # duplicates
        self.assertEqual(extract_names("1. https://alpha.example/dental\n2. Beta Dental - see www.beta.example"), ["Beta Dental"])
        self.assertEqual(extract_names("I'm not sure about this.\n1. I don't know of any\n2. Sorry, no information"), [])
        self.assertEqual(extract_names(""), [])
        self.assertEqual(extract_names(None), [])
        self.assertEqual(extract_names("1. " + "x" * 5000), [])
        self.assertEqual(extract_names("1. Zahnarzt Müller\n2. 歯科医院\n3. النور لطب الأسنان"),
                         ["Zahnarzt Müller", "歯科医院", "النور لطب الأسنان"])
        self.assertEqual(extract_names("1. A\n2. Bb"), ["Bb"])                         # 2 to 80 characters
        many = "\n".join(f"{i}. Business Number {chr(97 + i)}{chr(97 + i)}" for i in range(20))
        self.assertEqual(len(extract_names(many)), 12)
        text = "1. **Alpha Dental** - blurb\n- Beta (x)\nnoise\n2. Gamma: y"
        self.assertEqual(extract_names(text), extract_names(text))


if __name__ == "__main__":
    unittest.main()
