import sys
import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

from config import system_prompt
from call_function import call_function, available_functions


def main():
    load_dotenv()

    verbose = "--verbose" in sys.argv
    args = []
    for arg in sys.argv[1:]:
        if not arg.startswith("--"):
            args.append(arg)

    if not args:
        print("AI Code Assistant")
        print('\nUsage: python main.py "your prompt here" [--verbose]')
        print('Example: python main.py "How do I fix the calculator?"')
        sys.exit(1)

    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    user_prompt = " ".join(args)

    if verbose:
        print(f"User prompt: {user_prompt}\n")

    messages = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]

    generate_content(client, messages, verbose)


def generate_content(client, messages, verbose):
    for i in range(20):
        if verbose:
            print(f"--- Iteration {i+1} ---")

        try:
            response = client.models.generate_content(
                model="gemini-2.0-flash-001",
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions], system_instruction=system_prompt
                ),
            )

            if verbose:
                print("Prompt tokens:", response.usage_metadata.prompt_token_count)
                print(
                    "Response tokens:",
                    response.usage_metadata.candidates_token_count,
                )

            # Add the model's response to the conversation history.
            # This is important for maintaining context.
            messages.append(response.candidates[0].content)

            # If the model's response contains function calls, we must process them.
            if response.function_calls:
                function_responses = []
                for function_call in response.function_calls:
                    result = call_function(function_call, verbose)
                    function_responses.append(result.parts[0])

                # Add the tool's responses to the conversation history.
                messages.append(types.Content(role="tool", parts=function_responses))

                # Continue the loop to let the model process the tool's response.
                continue

            # If we are here, it means the model has not returned any function calls.
            # This is the final response.
            print(f"\nFinal response:\n{response.text}")
            break

        except Exception as e:
            print(f"An error occurred: {e}")
            break

    else:
        print("Maximum iterations reached.")


if __name__ == "__main__":
    main()