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
5. Mood score (0-100, where 0 is very negative and 100 is very positive, considering the overall tone, the number of completed actions, and the general vibe of the members in the conversation)

Return as markdown followed by a JSON block:
```json
{{
  "topics": ["topic1", "topic2"],
  "actions": [{{"text": "action", "owner": "person"}}],
  "open_questions": ["question1"],
  "tone": "positive",
  "mood_score": 95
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
        channel_name: str
    ) -> Dict[str, Any]:
        """
        Summarize a list of Slack messages.

        Args:
            messages: List of message dicts with 'user', 'text', 'ts'
            channel_name: Name of the channel

        Returns:
            Dictionary with 'markdown', 'topics', 'actions', 'open_questions', 'tone'
        """
        if not messages:
            return self._empty_summary()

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
                f"[{msg['user']}]: {msg['text']}"
                for msg in chunk_messages
            ])
            chunks.append(Document(page_content=chunk_text))

        return chunks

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

                return {
                    "markdown": markdown_part,
                    "topics": metadata.get("topics", []),
                    "actions": metadata.get("actions", []),
                    "open_questions": metadata.get("open_questions", []),
                    "tone": metadata.get("tone", "neutral"),
                    "mood_score": metadata.get("mood_score", 50)
                }
            else:
                # Fallback: return markdown only
                return {
                    "markdown": response_text,
                    "topics": [],
                    "actions": [],
                    "open_questions": [],
                    "tone": "neutral"
                }

        except (json.JSONDecodeError, IndexError, KeyError) as e:
            # Graceful fallback on parsing errors
            return {
                "markdown": response_text,
                "topics": [],
                "actions": [],
                "open_questions": [],
                "tone": "neutral"
            }

    def _empty_summary(self) -> Dict[str, Any]:
        """Return empty summary for channels with no messages."""
        return {
            "markdown": "No messages found in the selected time range.",
            "topics": [],
            "actions": [],
            "open_questions": [],
            "tone": "neutral",
            "mood_score": 50
        }
