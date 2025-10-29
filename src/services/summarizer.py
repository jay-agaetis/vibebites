"""
Cohere-powered summarization engine using LangChain.
Implements Map-Reduce pattern for processing Slack messages.
"""
from typing import List, Dict, Any
import json
from langchain_cohere import ChatCohere
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import PromptTemplate
from langchain.chains.summarize import load_summarize_chain
from langchain.docstore.document import Document


class SlackSummarizer:
    """Summarizes Slack messages using Cohere LLM."""

    # Map prompt for chunk summarization
    MAP_PROMPT_TEMPLATE = """You are a Slack recap assistant. Summarize this chat slice in 3-5 bullet points.
Include: main topics, decisions/actions, open questions, and tone.
Return only markdown bullets.

Messages:
{text}

Summary:"""

    # Reduce prompt for final recap
    REDUCE_PROMPT_TEMPLATE = """Combine the chunk summaries into a single recap.

Chunk Summaries:
{text}

Create a comprehensive summary with:
1. Top topics (list)
2. Key decisions/actions with owners if mentioned (list)
3. Open questions (list)
4. Overall tone (one word: positive/neutral/negative/mixed)

Return as markdown followed by a JSON block:
```json
{{
  "topics": ["topic1", "topic2"],
  "actions": [{{"text": "action", "owner": "person"}}],
  "open_questions": ["question1"],
  "tone": "positive"
}}
```

Final Recap:"""

    def __init__(
        self,
        api_key: str,
        model: str = "command",
        temperature: float = 0.3,
        chunk_size: int = 50,
        chunk_overlap: int = 5
    ):
        """
        Initialize the summarizer.

        Args:
            api_key: Cohere API key
            model: Cohere model name
            temperature: LLM temperature
            chunk_size: Number of messages per chunk
            chunk_overlap: Overlap between chunks
        """
        self.llm = ChatCohere(
            cohere_api_key=api_key,
            model=model,
            temperature=temperature
        )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def summarize_messages(
        self,
        messages: List[Dict[str, Any]],
        channel_name: str,
        user_resolver=None
    ) -> Dict[str, Any]:
        """
        Summarize a list of Slack messages.

        Args:
            messages: List of message dicts with 'user', 'text', 'ts'
            channel_name: Name of the channel
            user_resolver: Optional function to resolve user IDs to names (e.g., fetcher.get_user_name)

        Returns:
            Dictionary with 'markdown', 'topics', 'actions', 'open_questions', 'tone'
        """
        if not messages:
            return self._empty_summary()

        # Store user resolver for use in document conversion
        self.user_resolver = user_resolver
        self._user_cache = {}

        # Convert messages to text documents
        docs = self._messages_to_documents(messages)

        # If very few messages, skip map-reduce and use direct summarization
        if len(messages) < self.chunk_size:
            return self._summarize_direct(docs, channel_name)

        # Use map-reduce for larger message sets
        return self._summarize_map_reduce(docs, channel_name)

    def _messages_to_documents(self, messages: List[Dict[str, Any]]) -> List[Document]:
        """Convert Slack messages to LangChain documents."""
        # Combine messages into chunks
        chunks = []
        for i in range(0, len(messages), self.chunk_size - self.chunk_overlap):
            chunk_messages = messages[i:i + self.chunk_size]
            chunk_text = "\n".join([
                f"[{self._resolve_user(msg['user'])}]: {self._resolve_mentions(msg['text'])}"
                for msg in chunk_messages
            ])
            chunks.append(Document(page_content=chunk_text))

        return chunks

    def _resolve_user(self, user_id: str) -> str:
        """
        Resolve a user ID to a display name.

        Args:
            user_id: Slack user ID

        Returns:
            User display name or ID if resolution fails
        """
        if user_id in self._user_cache:
            return self._user_cache[user_id]

        if hasattr(self, 'user_resolver') and self.user_resolver:
            try:
                user_name = self.user_resolver(user_id)
                self._user_cache[user_id] = user_name
                return user_name
            except:
                return user_id
        return user_id

    def _resolve_mentions(self, text: str) -> str:
        """
        Resolve user mentions in message text from <@USERID> format to names.
        Also cleans up other Slack formatting like channel mentions and links.

        Args:
            text: Message text that may contain mentions like <@U12345>

        Returns:
            Text with mentions replaced by user names and cleaned formatting
        """
        import re

        if not text:
            return text

        # Pattern to match Slack user mentions: <@USERID> or <@USERID|username>
        mention_pattern = r'<@([A-Z0-9]+)(?:\|[^>]+)?>'

        def replace_mention(match):
            user_id = match.group(1)
            if hasattr(self, 'user_resolver') and self.user_resolver:
                user_name = self._resolve_user(user_id)
                return f"@{user_name}"
            return match.group(0)  # Return original if no resolver

        text = re.sub(mention_pattern, replace_mention, text)

        # Clean up channel mentions: <#CHANNELID|channel-name> -> #channel-name
        text = re.sub(r'<#[A-Z0-9]+\|([^>]+)>', r'#\1', text)

        # Clean up links: <https://example.com|example> -> example.com or just URL
        text = re.sub(r'<(https?://[^\|>]+)\|([^>]+)>', r'\2', text)
        text = re.sub(r'<(https?://[^>]+)>', r'\1', text)

        return text

    def _summarize_direct(
        self,
        docs: List[Document],
        channel_name: str
    ) -> Dict[str, Any]:
        """Summarize small message sets directly without map-reduce."""
        # Combine all documents
        combined_text = "\n\n".join([doc.page_content for doc in docs])

        # Use reduce prompt directly
        reduce_prompt = PromptTemplate(
            template=self.REDUCE_PROMPT_TEMPLATE,
            input_variables=["text"]
        )

        # Get summary from LLM
        formatted_prompt = reduce_prompt.format(text=combined_text)
        response = self.llm.invoke(formatted_prompt)

        # Parse response
        return self._parse_summary_response(response.content, channel_name)

    def _summarize_map_reduce(
        self,
        docs: List[Document],
        channel_name: str
    ) -> Dict[str, Any]:
        """Summarize using map-reduce pattern."""
        # Create prompts
        map_prompt = PromptTemplate(
            template=self.MAP_PROMPT_TEMPLATE,
            input_variables=["text"]
        )

        reduce_prompt = PromptTemplate(
            template=self.REDUCE_PROMPT_TEMPLATE,
            input_variables=["text"]
        )

        # Load summarize chain with map-reduce
        chain = load_summarize_chain(
            llm=self.llm,
            chain_type="map_reduce",
            map_prompt=map_prompt,
            combine_prompt=reduce_prompt,
            verbose=False
        )

        # Run summarization
        result = chain.invoke({"input_documents": docs})
        output_text = result.get("output_text", "")

        # Parse response
        return self._parse_summary_response(output_text, channel_name)

    def _parse_summary_response(
        self,
        response_text: str,
        channel_name: str
    ) -> Dict[str, Any]:
        """
        Parse LLM response to extract markdown and JSON metadata.

        Args:
            response_text: Raw LLM response
            channel_name: Channel name for fallback

        Returns:
            Structured summary dict
        """
        try:
            # Try to extract JSON block
            if "```json" in response_text:
                # Split markdown and JSON
                parts = response_text.split("```json")
                markdown_part = parts[0].strip()
                json_part = parts[1].split("```")[0].strip()

                # Parse JSON
                metadata = json.loads(json_part)

                # Clean up user IDs from markdown and metadata
                markdown_part = self._clean_user_ids(markdown_part)
                topics = [self._clean_user_ids(t) for t in metadata.get("topics", [])]
                actions = metadata.get("actions", [])
                if actions:
                    actions = [
                        {
                            "text": self._clean_user_ids(a.get("text", "")) if isinstance(a, dict) else self._clean_user_ids(str(a)),
                            "owner": self._clean_user_ids(a.get("owner", "Unknown")) if isinstance(a, dict) else "Unknown"
                        } if isinstance(a, dict) else self._clean_user_ids(str(a))
                        for a in actions
                    ]
                open_questions = [self._clean_user_ids(q) for q in metadata.get("open_questions", [])]

                return {
                    "markdown": markdown_part,
                    "topics": topics,
                    "actions": actions,
                    "open_questions": open_questions,
                    "tone": metadata.get("tone", "neutral")
                }
            else:
                # Fallback: return markdown only
                return {
                    "markdown": self._clean_user_ids(response_text),
                    "topics": [],
                    "actions": [],
                    "open_questions": [],
                    "tone": "neutral"
                }

        except (json.JSONDecodeError, IndexError, KeyError) as e:
            # Graceful fallback on parsing errors
            return {
                "markdown": self._clean_user_ids(response_text),
                "topics": [],
                "actions": [],
                "open_questions": [],
                "tone": "neutral"
            }

    def _clean_user_ids(self, text: str) -> str:
        """
        Remove user IDs in parentheses from text that the LLM may have included.
        Converts "(U03KQ1D59JM)" or " (U03KQ1D59JM)" to empty string.

        Args:
            text: Text that may contain user IDs in parentheses

        Returns:
            Cleaned text
        """
        import re

        if not isinstance(text, str):
            return text

        # Remove user IDs in parentheses: (U12345) or (U12345, U67890)
        text = re.sub(r'\s*\([U][A-Z0-9,\s]+\)', '', text)

        return text

    def _empty_summary(self) -> Dict[str, Any]:
        """Return empty summary for channels with no messages."""
        return {
            "markdown": "No messages found in the selected time range.",
            "topics": [],
            "actions": [],
            "open_questions": [],
            "tone": "neutral"
        }

    def detect_insights(self, summary_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Detect AI-powered insights from summary data.

        Args:
            summary_data: Summary dictionary with topics, actions, questions, tone

        Returns:
            List of insight dictionaries with type, message, and severity
        """
        insights = []

        # Detect urgent action items
        urgent_keywords = ['urgent', 'asap', 'emergency', 'critical', 'immediately', 'deadline']
        actions = summary_data.get('actions', [])

        for action in actions:
            action_text = action.get('text', '') if isinstance(action, dict) else str(action)
            if any(keyword in action_text.lower() for keyword in urgent_keywords):
                insights.append({
                    'type': 'urgent_action',
                    'severity': 'high',
                    'icon': '🔴',
                    'message': f"Urgent action item identified: {action_text[:100]}"
                })

        # Detect blocked/stalled discussions
        blocked_keywords = ['blocked', 'blocker', 'stuck', 'waiting for', 'can\'t proceed', 'held up']
        markdown = summary_data.get('markdown', '')

        if any(keyword in markdown.lower() for keyword in blocked_keywords):
            insights.append({
                'type': 'blocker',
                'severity': 'warning',
                'icon': '⚠️',
                'message': "Potential blocker or dependency detected in discussion"
            })

        # Detect many open questions (engagement issue)
        open_questions = summary_data.get('open_questions', [])
        if len(open_questions) >= 3:
            insights.append({
                'type': 'high_questions',
                'severity': 'info',
                'icon': '❓',
                'message': f"{len(open_questions)} unanswered questions - may need follow-up"
            })

        # Detect negative tone
        tone = summary_data.get('tone', 'neutral')
        if tone == 'negative':
            insights.append({
                'type': 'negative_tone',
                'severity': 'warning',
                'icon': '😟',
                'message': "Negative conversation tone detected - may indicate team concerns"
            })

        # Detect high action item load
        if len(actions) >= 5:
            insights.append({
                'type': 'high_workload',
                'severity': 'info',
                'icon': '📋',
                'message': f"{len(actions)} action items identified - significant workload"
            })

        # Detect decision-making (positive insight)
        decision_keywords = ['decided', 'agreed', 'approved', 'finalized', 'confirmed']
        if any(keyword in markdown.lower() for keyword in decision_keywords):
            insights.append({
                'type': 'decisions_made',
                'severity': 'success',
                'icon': '✅',
                'message': "Key decisions or agreements reached"
            })

        # Detect low engagement (few topics, few actions)
        topics = summary_data.get('topics', [])
        if len(topics) <= 1 and len(actions) == 0:
            insights.append({
                'type': 'low_engagement',
                'severity': 'info',
                'icon': '💤',
                'message': "Low discussion activity - minimal topics or action items"
            })

        return insights
