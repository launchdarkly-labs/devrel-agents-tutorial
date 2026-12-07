#!/usr/bin/env python3
"""
Simple Traffic Generator with AI

1. Ask Claude for topics from the sample textbook in kb/
2. Generate queries using random topic/complexity
3. Send to API
4. Get AI feedback on response
5. Send feedback to API

Usage:
    python traffic_generator.py --queries 50 --delay 2
"""

import requests
import time
import argparse
import random
import os
from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

class TrafficGenerator:
    def __init__(self, pii_percentage=15):
        self.api_base_url = f"http://{os.getenv('API_HOST', 'localhost')}:{os.getenv('API_PORT', '8000')}"
        self.claude = Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
        self.pii_percentage = pii_percentage
        
        # User context for API calls
        self.user_context = {
            "country": "US",
            "plan": "paid", 
            "region": "other"
        }
        
        # Unique user ID counter
        self.session_id = int(time.time())
        self.user_counter = 0

    def get_user_id(self):
        """Generate unique user ID"""
        self.user_counter += 1
        return f"user_{self.session_id}_{self.user_counter}"

    def generate_topics(self):
        """Ask Claude for topics from the sample textbook (Sutton & Barto)"""
        print("📚 Generating base topics...")
        
        try:
            response = self.claude.messages.create(
                model="claude-haiku-5-5",
                max_tokens=800,
                thinking={"type": "disabled"},
                messages=[{
                    "role": "user",
                    "content": "List 15 reinforcement learning topics from the Sutton & Barto textbook. Just return a simple list of topics."
                }]
            )
            
            # Parse topics from response
            topics_text = response.content[0].text
            topics = [line.strip().lstrip('-•*0123456789. ') for line in topics_text.split('\n') if line.strip()]
            topics = [t for t in topics if len(t) > 3][:15]  # Clean and limit to 15
            
            if not topics:
                raise ValueError("No topics extracted")
                
            print(f"✅ Generated {len(topics)} base topics")
            return topics
            
        except Exception as e:
            print(f"❌ Error generating topics, using defaults: {e}")
            return [
                "Q-learning", "SARSA", "Policy gradients", "Actor-critic methods",
                "Temporal difference learning", "Monte Carlo methods", "Dynamic programming",
                "Exploration vs exploitation", "Markov Decision Processes", "Value functions"
            ]

    def generate_query(self, topic, complexity, inject_pii=False):
        """Generate a query about the topic at given complexity, optionally with PII"""
        if inject_pii:
            prompt = f"""Generate a single question about "{topic}" at {complexity} level that includes realistic PII.
Include at least one of these PII types (pick randomly):
- Email address (e.g., john.smith@company.com)
- Phone number (e.g., 555-123-4567)
- Full name (e.g., John Smith, Sarah Johnson)
- Address (e.g., 123 Main St, New York, NY)
- Company name (e.g., Acme Corp, Globex Inc)
- Title/role (e.g., Product Manager, DevOps Engineer)

Make it sound natural, like a real user asking about their specific situation.
Just return the question, nothing else.

Complexity guide:
- basic: Simple what/how questions
- intermediate: Configuration or best practices
- advanced: Complex scenarios or architecture"""
        else:
            prompt = f"""Generate a single question about "{topic}" at {complexity} level.
Just return the question, nothing else.

Complexity guide:
- basic: Simple what/how questions
- intermediate: Configuration or best practices
- advanced: Complex scenarios or architecture"""

        try:
            response = self.claude.messages.create(
                model="claude-haiku-5-5",
                max_tokens=150,
                thinking={"type": "disabled"},
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text.strip()
        except Exception:
            # Fallback query
            if inject_pii:
                pii_templates = {
                    "basic": f"What is {topic} for my account john.smith@company.com?",
                    "intermediate": f"How do I configure {topic} for user Sarah Johnson at 555-123-4567?",
                    "advanced": f"What's the best {topic} architecture for our team at 123 Main St, New York?"
                }
                return pii_templates[complexity]
            else:
                templates = {
                    "basic": f"What is {topic}?",
                    "intermediate": f"How do I configure {topic}?",
                    "advanced": f"What's the best architecture for {topic} at scale?"
                }
                return templates[complexity]

    def send_chat(self, query):
        """Send query to API and get response"""
        user_id = self.get_user_id()
        
        try:
            # Add user_id to context
            full_context = {**self.user_context, "user": user_id}

            response = requests.post(
                f"{self.api_base_url}/chat",
                json={
                    "message": query,
                    "user_id": user_id,
                    "user_context": full_context
                },
                timeout=2000
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "user_id": user_id,
                    "conversation_id": data.get("id"),  # Use "id" field from response
                    "response": data.get("response", ""),
                    "variation_key": data.get("variation_key"),
                    "model": data.get("model"),
                    "tool_calls": data.get("tool_calls", [])  # Add tool_calls from response
                }
            else:
                return {"success": False}
                
        except Exception as e:
            print(f"  Chat error: {e}")
            return {"success": False}

    def evaluate_response(self, query, response):
        """Ask Claude to evaluate if user would give feedback"""
        # Every Claude call here disables thinking: Haiku 5.5 thinks by default, which uses up these small max_tokens budgets
        prompt = f"""Based on this Q&A, would a user give feedback?

Question: {query[:200]}
Answer: {response[:500]}

Reply with ONLY one of these:
- positive (good answer, user would thumbs up)
- negative (poor answer, user would thumbs down)  
- none (okay answer, user wouldn't bother rating)

Users give a thumbs up to answers that fully and correctly answer the question, a thumbs down to answers that are wrong, evasive, or ask for information the question already gave, and no rating to answers that only partly help."""

        try:
            response = self.claude.messages.create(
                model="claude-haiku-5-5",
                max_tokens=10,
                thinking={"type": "disabled"},
                messages=[{"role": "user", "content": prompt}]
            )
            
            feedback = response.content[0].text.strip().lower()
            if "positive" in feedback:
                return "positive"
            elif "negative" in feedback:
                return "negative"
            else:
                return "none"
                
        except Exception:
            return "none"  # Default to no feedback on error

    def send_feedback(self, chat_data, query, feedback_type):
        """Send feedback to API"""
        if feedback_type == "none" or not chat_data["success"]:
            return
            
        try:
            requests.post(
                f"{self.api_base_url}/feedback",
                json={
                    "user_id": chat_data["user_id"],
                    "message_id": chat_data["conversation_id"],
                    "user_query": query,
                    "ai_response": chat_data["response"],
                    "feedback": feedback_type,
                    "variation_key": chat_data.get("variation_key", "unknown"),
                    "model": chat_data.get("model", "unknown"),
                    "tool_calls": chat_data.get("tool_calls", []),  # Add required tool_calls field
                    "source": "simulated",
                    "user_context": {**self.user_context, "user": chat_data["user_id"]}  # Same context as the chat request
                },
                timeout=10
            )
        except Exception:
            pass  # Ignore feedback errors

    def run(self, num_queries, delay):
        """Main execution loop"""
        print(f"\n🚀 Starting {num_queries} queries with {delay}s delay\n")

        # Step 1: Get topics from the sample textbook
        topics = self.generate_topics()
        complexities = ["basic", "intermediate", "advanced"]

        # Step 2: Generate and process queries
        for i in range(num_queries):
            # Random selection
            topic = random.choice(topics)
            complexity = random.choice(complexities)

            # Use configurable PII percentage
            inject_pii = random.random() < (self.pii_percentage / 100.0)
            pii_indicator = " [PII]" if inject_pii else ""

            print(f"\n[{i+1}/{num_queries}] {topic} ({complexity}){pii_indicator}")

            # Generate query
            query = self.generate_query(topic, complexity, inject_pii)
            print(f"  Q: {query[:80]}...")

            # Add small delay to prevent Claude API rate limiting
            time.sleep(1)

            # Send to API
            chat_data = self.send_chat(query)

            if chat_data["success"]:
                print(f"  A: {chat_data['response'][:80]}...")

                # Add small delay before evaluation
                time.sleep(1)

                # Evaluate response
                feedback = self.evaluate_response(query, chat_data["response"])

                if feedback == "positive":
                    print("  👍 Positive feedback")
                elif feedback == "negative":
                    print("  👎 Negative feedback")
                else:
                    print("  😐 No feedback")

                # Send feedback to API
                self.send_feedback(chat_data, query, feedback)
            else:
                print("  ❌ API call failed")

            # Delay between requests
            if delay > 0 and i < num_queries - 1:
                time.sleep(delay)

        try:
            requests.post(f"{self.api_base_url}/admin/flush", timeout=10)
        except Exception:
            pass

        print("\n✅ Complete\n")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--queries', type=int, default=50, help='Number of queries')
    parser.add_argument('--delay', type=float, default=2.0, help='Delay between queries')
    parser.add_argument('--pii-percentage', type=int, default=15, help='Percentage of queries that should contain PII (0-100)')

    args = parser.parse_args()

    # Validate PII percentage
    if args.pii_percentage < 0 or args.pii_percentage > 100:
        print("❌ Error: PII percentage must be between 0 and 100")
        return

    generator = TrafficGenerator(pii_percentage=args.pii_percentage)
    generator.run(args.queries, args.delay)

if __name__ == "__main__":
    main()
