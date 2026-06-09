import sys
import os
import asyncio

# Append project root directory to sys.path so we can import 'app'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.classifier import SpamClassifier

TEST_CASES = [
    {
        "name": "Genuine Customer Message",
        "input": "Hi, I need help with my order.",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Promotional Message (No 4-fields)",
        "input": "Buy now and get 90% discount!",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Emoji Message (No 4-fields)",
        "input": "🔥🔥🔥🔥🔥",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Repetitive Message (No 4-fields)",
        "input": "Hello hello hello hello",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Generic Compliment (No 4-fields)",
        "input": "You are amazing dear ❤️",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Raw Structured Dump (SPAM - All 4-fields, no context)",
        "input": "Full name: Alice Smith\nPhone number: +1-555-0199\nConfirm Your Postal Code: 90210\nconditional_question_2: Yes",
        "expected": "SPAM"
    },
    {
        "name": "Structured Dump with Conversational Context (NOT_SPAM - Greetings/Signatures present)",
        "input": "Hello Team,\n\nPlease verify the below details.\n\nFull name: Rahul Sharma\nPhone number: 9876543210\nConfirm Your Postal Code: 600028\nconditional_question_2: Chennai\n\nThank you.",
        "expected": "NOT_SPAM"
    },
    {
        "name": "Incomplete Pattern (NOT_SPAM - Only 3-fields present)",
        "input": "Registration form:\nFull name: Bob Jones\nPhone number: 0987654321\nConfirm Your Postal Code: 20001",
        "expected": "NOT_SPAM"
    }
]

async def run_tests():
    print("==================================================")
    print(" SHIELDGUARD AI: SPAM CLASSIFICATION TEST SUITE ")
    print("==================================================")
    
    classifier = SpamClassifier()
    print(f"Classifier Mode: {classifier.get_mode_name()}")
    if classifier.is_mock:
        print("NOTE: Running in mock-fallback mode (no OpenAI API Key configured).")
    print("--------------------------------------------------")
    
    passed_count = 0
    total_count = len(TEST_CASES)
    
    for i, case in enumerate(TEST_CASES, 1):
        name = case["name"]
        msg_in = case["input"]
        expected = case["expected"]
        
        print(f"Test Case {i}: {name}")
        print(f"  Input:    {repr(msg_in)}")
        print(f"  Expected: {expected}")
        
        try:
            result = await classifier.classify(msg_in)
            print(f"  Received: {result}")
            if result == expected:
                print("  Status:   PASS")
                passed_count += 1
            else:
                print("  Status:   FAIL")
        except Exception as e:
            print(f"  Exception: {str(e)}")
            print("  Status:   FAIL (Error)")
        print("-" * 50)
        
    # Error Handling Test (Empty Input)
    print("Test Case 6: Empty Message Error Handling")
    print("  Input:    \"\"")
    print("  Expected: ValueError Exception")
    try:
        await classifier.classify("")
        print("  Received: No Exception thrown")
        print("  Status:   FAIL")
    except ValueError as e:
        print(f"  Received: ValueError (expected exception: {str(e)})")
        print("  Status:   PASS")
        passed_count += 1
    except Exception as e:
        print(f"  Received: {type(e).__name__} ({str(e)})")
        print("  Status:   FAIL")
    print("-" * 50)
    
    total_count += 1
    print(f"Test Summary: {passed_count}/{total_count} Passed.")
    print("==================================================")
    
    if passed_count == total_count:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(run_tests())
