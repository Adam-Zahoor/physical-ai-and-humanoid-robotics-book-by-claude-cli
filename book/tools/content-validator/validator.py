#!/usr/bin/env python3
"""
Content Validator for Physical AI and Humanoid Robotics Book
This tool validates book content for consistency and quality.
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Tuple
import markdown
from bs4 import BeautifulSoup
import yaml


class ContentValidator:
    """Validator for book content quality and consistency."""

    def __init__(self, content_dir: str):
        """
        Initialize the validator.

        Args:
            content_dir: Directory containing book chapters
        """
        self.content_dir = Path(content_dir)
        self.validation_results = {
            "chapters": {},
            "overall_score": 0,
            "issues": []
        }

        # Define validation rules
        self.rules = {
            "min_word_count": 300,
            "max_word_count": 5000,
            "min_headings": 3,
            "required_elements": ["introduction", "conclusion", "key_terms"],
            "forbidden_patterns": [r"TODO", r"FIXME", r"placeholder", r"INSERT CONTENT"],
            "recommended_patterns": [r"figure", r"diagram", r"example", r"exercise"],
            "technical_accuracy_indicators": [
                "simulation", "code", "example", "implementation",
                "algorithm", "experiment", "test"
            ]
        }

    def load_markdown_content(self, md_file: Path) -> str:
        """Load content from markdown file."""
        with open(md_file, 'r', encoding='utf-8') as f:
            return f.read()

    def extract_text_and_structure(self, content: str) -> Dict:
        """Extract text content and structural elements."""
        # Convert markdown to HTML for easier parsing
        html = markdown.markdown(content)
        soup = BeautifulSoup(html, 'html.parser')

        # Extract text
        text = soup.get_text()

        # Extract headings
        headings = [h.get_text().strip() for h in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])]

        # Extract links
        links = [a.get('href', '') for a in soup.find_all('a')]

        # Extract images
        images = [img.get('src', '') for img in soup.find_all('img')]

        # Count words
        word_count = len(text.split())

        return {
            "text": text,
            "headings": headings,
            "links": links,
            "images": images,
            "word_count": word_count
        }

    def validate_word_count(self, content_info: Dict, file_path: Path) -> Tuple[bool, str]:
        """Validate that content has appropriate word count."""
        word_count = content_info["word_count"]
        if word_count < self.rules["min_word_count"]:
            return False, f"Word count too low ({word_count} < {self.rules['min_word_count']})"
        elif word_count > self.rules["max_word_count"]:
            return False, f"Word count too high ({word_count} > {self.rules['max_word_count']})"
        return True, f"Word count appropriate ({word_count} words)"

    def validate_headings(self, content_info: Dict, file_path: Path) -> Tuple[bool, str]:
        """Validate that content has sufficient headings for structure."""
        heading_count = len(content_info["headings"])
        if heading_count < self.rules["min_headings"]:
            return False, f"Too few headings ({heading_count} < {self.rules['min_headings']})"
        return True, f"Appropriate number of headings ({heading_count})"

    def validate_forbidden_content(self, content: str, file_path: Path) -> Tuple[bool, str]:
        """Validate that content doesn't contain forbidden patterns."""
        issues = []
        for pattern in self.rules["forbidden_patterns"]:
            if re.search(pattern, content, re.IGNORECASE):
                issues.append(f"Found forbidden pattern: {pattern}")

        if issues:
            return False, "; ".join(issues)
        return True, "No forbidden content found"

    def validate_required_elements(self, content: str, content_info: Dict, file_path: Path) -> Tuple[bool, str]:
        """Validate that content contains required elements."""
        missing_elements = []
        content_lower = content.lower()

        for element in self.rules["required_elements"]:
            if element not in content_lower:
                missing_elements.append(element)

        if missing_elements:
            return False, f"Missing required elements: {', '.join(missing_elements)}"
        return True, "All required elements present"

    def validate_pedagogical_quality(self, content: str, content_info: Dict, file_path: Path) -> Tuple[bool, str]:
        """Validate pedagogical quality indicators."""
        found_indicators = []
        content_lower = content.lower()

        for indicator in self.rules["recommended_patterns"]:
            if indicator in content_lower:
                found_indicators.append(indicator)

        if not found_indicators:
            return False, "No pedagogical indicators found (figures, examples, exercises)"
        return True, f"Found pedagogical indicators: {', '.join(found_indicators)}"

    def validate_technical_accuracy(self, content: str, content_info: Dict, file_path: Path) -> Tuple[bool, str]:
        """Validate technical accuracy indicators."""
        found_indicators = []
        content_lower = content.lower()

        for indicator in self.rules["technical_accuracy_indicators"]:
            if indicator in content_lower:
                found_indicators.append(indicator)

        if not found_indicators:
            return False, "No technical content indicators found"
        return True, f"Found technical indicators: {', '.join(found_indicators)}"

    def calculate_quality_score(self, validation_results: List[Tuple[bool, str]]) -> float:
        """Calculate overall quality score based on validation results."""
        passed_count = sum(1 for result, _ in validation_results if result)
        total_count = len(validation_results)
        return (passed_count / total_count) * 100 if total_count > 0 else 0

    def validate_file(self, file_path: Path) -> Dict:
        """Validate a single content file."""
        print(f"Validating: {file_path.name}")

        # Load content
        content = self.load_markdown_content(file_path)
        content_info = self.extract_text_and_structure(content)

        # Run all validations
        validations = [
            self.validate_word_count(content_info, file_path),
            self.validate_headings(content_info, file_path),
            self.validate_forbidden_content(content, file_path),
            self.validate_required_elements(content, content_info, file_path),
            self.validate_pedagogical_quality(content, content_info, file_path),
            self.validate_technical_accuracy(content, content_info, file_path)
        ]

        # Calculate score
        score = self.calculate_quality_score(validations)

        # Prepare result
        result = {
            "file": str(file_path),
            "valid": all(result[0] for result in validations),
            "score": round(score, 2),
            "validations": [
                {"rule": f"Validation {i+1}", "passed": result[0], "message": result[1]}
                for i, result in enumerate(validations)
            ],
            "content_info": {
                "word_count": content_info["word_count"],
                "heading_count": len(content_info["headings"]),
                "image_count": len(content_info["images"]),
                "link_count": len(content_info["links"])
            }
        }

        return result

    def validate_all_content(self) -> Dict:
        """Validate all content files in the directory."""
        print("Starting content validation...")

        # Find all markdown files in content directory
        md_files = list(self.content_dir.rglob("*.md"))

        all_results = {}
        total_score = 0
        valid_files = 0

        for md_file in md_files:
            # Skip non-chapter files that aren't main content
            if any(skip in md_file.name.lower() for skip in ['glossary', 'summary', 'applications', 'diagram']):
                continue

            try:
                result = self.validate_file(md_file)
                all_results[str(md_file)] = result

                if result["valid"]:
                    valid_files += 1

                total_score += result["score"]

            except Exception as e:
                error_result = {
                    "file": str(md_file),
                    "valid": False,
                    "score": 0,
                    "error": str(e),
                    "validations": [{"rule": "Processing Error", "passed": False, "message": str(e)}],
                    "content_info": {}
                }
                all_results[str(md_file)] = error_result
                self.validation_results["issues"].append(f"Error validating {md_file}: {e}")

        # Calculate overall statistics
        if all_results:
            overall_score = total_score / len(all_results)
        else:
            overall_score = 0

        self.validation_results = {
            "chapters": all_results,
            "overall_score": round(overall_score, 2),
            "valid_files": valid_files,
            "total_files": len(all_results),
            "issues": self.validation_results["issues"]
        }

        return self.validation_results

    def generate_report(self, results: Dict) -> str:
        """Generate a human-readable validation report."""
        report = []
        report.append("# Content Validation Report\n")
        report.append(f"**Overall Quality Score: {results['overall_score']}/100**\n")
        report.append(f"**Valid Files: {results['valid_files']}/{results['total_files']}**\n")

        if results['issues']:
            report.append("## Issues Found\n")
            for issue in results['issues']:
                report.append(f"- {issue}\n")

        report.append("\n## Chapter Details\n")
        for file_path, result in results['chapters'].items():
            status = "✅" if result['valid'] else "❌"
            report.append(f"### {status} {Path(file_path).name}\n")
            report.append(f"- **Score**: {result['score']}/100\n")
            report.append(f"- **Word Count**: {result['content_info']['word_count']}\n")
            report.append(f"- **Headings**: {result['content_info']['heading_count']}\n")
            report.append(f"- **Images**: {result['content_info']['image_count']}\n")
            report.append(f"- **Links**: {result['content_info']['link_count']}\n")

            report.append("- **Validations**:\n")
            for validation in result['validations']:
                check = "✅" if validation['passed'] else "❌"
                report.append(f"  - {check} {validation['message']}\n")

            report.append("\n")

        return "\n".join(report)

    def save_report(self, results: Dict, output_file: str = "validation_report.md"):
        """Save validation report to file."""
        report = self.generate_report(results)
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"Validation report saved to: {output_file}")


def main():
    """Command-line interface for the content validator."""
    import argparse

    parser = argparse.ArgumentParser(description="Content Validator for Physical AI Book")
    parser.add_argument("--content-dir", default="book/chapters", help="Directory containing book chapters")
    parser.add_argument("--output-file", default="book/tools/content-validator/validation_report.md", help="Output report file")

    args = parser.parse_args()

    validator = ContentValidator(args.content_dir)
    results = validator.validate_all_content()
    validator.save_report(results, args.output_file)

    print(f"\nValidation complete!")
    print(f"Overall Score: {results['overall_score']}/100")
    print(f"Valid Files: {results['valid_files']}/{results['total_files']}")


if __name__ == "__main__":
    main()