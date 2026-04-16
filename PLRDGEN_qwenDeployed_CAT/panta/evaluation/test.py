import yaml
import re

def fix_existing_test_signature(yaml_text: str) -> str:
    """
    在 YAML 文本中自动修复 existing_test_function_signature 行：
    若其后没有 '|'，则插入 '|\\n'。
    """
    pattern = r'^(existing_test_function_signature:\s*)(?!\|)([^\n]*)'
    replacement = r'\1|\n  \2'
    return re.sub(pattern, replacement, yaml_text, flags=re.MULTILINE)

a = """```yaml
language: Java
existing_test_function_signature: 
  @Test public void testExample() {
new_tests:
- test_behavior: Test that the withNullString method throws an IllegalArgumentException when given an empty string.
  test_name: testWithNullStringEmpty
  test_code: |
    @Test
    public void testWithNullStringEmpty() {
      try {
        CSVFormat.DEFAULT.withNullString("");
        fail("Expected IllegalArgumentException");
      } catch (IllegalArgumentException e) {
        // expected
      }
    }
  new_imports_code: 
- test_behavior: Test that the withEscape method throws an IllegalArgumentException when given a null character.
  test_name: testWithEscapeNull
  test_code: |
    @Test
    public void testWithEscapeNull() {
      try {
        CSVFormat.DEFAULT.withEscape('\0');
        fail("Expected IllegalArgumentException");
      } catch (IllegalArgumentException e) {
        // expected
      }
    }
  new_imports_code: 
- test_behavior: Test that the withDelimiter method throws an IllegalArgumentException when given a whitespace character.
  test_name: testWithDelimiterWhitespace
  test_code: |
    @Test
    public void testWithDelimiterWhitespace() {
      try {
        CSVFormat.DEFAULT.withDelimiter(' ');
        fail("Expected IllegalArgumentException");
      } catch (IllegalArgumentException e) {
        // expected
      }
    }
  new_imports_code:
```"""
a = a.strip().removeprefix("```yaml").rstrip("`")
a = a.replace('\x00', '')
a = fix_existing_test_signature(a)
print(a)
print(yaml.safe_load(a))
