import google.generativeai as genai
import logging
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import json
import time

class LlmProcessor:
    def __init__(self, 
                 model_name: str = "gemini-1.5-flash",
                 api_key: Optional[str] = None,
                 max_tokens: int = 1500,
                 temperature: float = 0.7,
                 provider: str = "gemini"):
        """
        Initialize LLM processor
        
        Args:
            model_name: Name of the LLM model to use
            api_key: Gemini API key
            max_tokens: Maximum tokens in response
            temperature: Response randomness (0-1)
            provider: LLM provider (should be 'gemini')
        """
        self.model_name = model_name
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.provider = provider
        self.query_count = 0
        self.total_tokens_used = 0
        
        # Initialize Gemini client
        if api_key:
            genai.configure(api_key=api_key)
        
        # Initialize the model
        generation_config = genai.types.GenerationConfig(
            max_output_tokens=max_tokens,
            temperature=temperature,
        )
        
        self.model = genai.GenerativeModel(
            model_name=model_name,
            generation_config=generation_config
        )
        
        # Response templates
        self.system_prompts = {
            'default': """You are a helpful AI assistant that provides accurate, 
                         comprehensive answers based on the given context. Always cite 
                         relevant sources when available.""",
            'legal': """You are a legal AI assistant specializing in constitutional 
                       and legal matters. Provide accurate, well-researched answers 
                       based on the provided legal documents and context.""",
            'factual': """You are a factual AI assistant. Provide accurate, 
                         objective information based strictly on the given context. 
                         Do not make assumptions or add information not present 
                         in the context."""
        }

    def _build_prompt(self, query: str, context: List[Dict], 
                     prompt_type: str = "default") -> str:
        """
        Build conversation prompt with context
        
        Args:
            query: User query
            context: List of relevant context documents
            prompt_type: Type of system prompt to use
            
        Returns:
            Formatted prompt for LLM
        """
        # Build context string
        context_parts = []
        for i, doc in enumerate(context, 1):
            text = doc.get('text', '')
            source = doc.get('source', f'Document {i}')
            score = doc.get('score', 0.0)
            
            context_parts.append(f"""
Source {i} (Relevance: {score:.2f}): {source}
Content: {text}
""")
        
        context_str = "\n".join(context_parts)
        
        # Build complete prompt
        system_prompt = self.system_prompts.get(prompt_type, self.system_prompts['default'])
        
        full_prompt = f"""
{system_prompt}

Context Information:
{context_str}

Question: {query}

Please provide a comprehensive answer based on the context provided above. 
If the context doesn't contain enough information to fully answer the question, 
please say so and provide what information is available.
"""
        
        return full_prompt

    def process_query(self, query: str, context: List[Dict] = None, 
                     prompt_type: str = "default") -> Dict[str, Any]:
        """
        Process a query using the LLM
        
        Args:
            query: User query string
            context: Optional context documents
            prompt_type: Type of prompt template to use
            
        Returns:
            Processed response with metadata
        """
        try:
            self.query_count += 1
            start_time = time.time()
            
            # Build prompt
            if context:
                prompt = self._build_prompt(query, context, prompt_type)
            else:
                system_prompt = self.system_prompts.get(prompt_type, self.system_prompts['default'])
                prompt = f"{system_prompt}\n\nQuestion: {query}"
            
            # Generate response with Gemini
            response = self.model.generate_content(prompt)
            
            # Extract response details
            content = response.text if response.text else "I apologize, but I couldn't generate a response."
            
            # Estimate token usage (Gemini doesn't provide exact counts in the same way)
            estimated_tokens = len(prompt.split()) + len(content.split())
            self.total_tokens_used += estimated_tokens
            
            processing_time = time.time() - start_time
            
            result = {
                'response': content,
                'model': self.model_name,
                'provider': self.provider,
                'finish_reason': 'completed',
                'token_usage': {
                    'total_tokens': estimated_tokens,
                    'prompt_tokens': len(prompt.split()),
                    'completion_tokens': len(content.split())
                },
                'processing_time': processing_time,
                'timestamp': datetime.now().isoformat(),
                'context_used': len(context) if context else 0,
                'prompt_type': prompt_type
            }
            
            logging.info(f"Gemini query processed in {processing_time:.2f}s, "
                        f"estimated tokens: {estimated_tokens}")
            
            return result
            
        except Exception as e:
            error_result = self.handle_error(e, query)
            return error_result

    def process_query_with_history(self, query: str, 
                                  conversation_history: List[Dict],
                                  context: List[Dict] = None) -> Dict[str, Any]:
        """
        Process query with conversation history
        
        Args:
            query: Current user query
            conversation_history: Previous conversation messages
            context: Optional context documents
            
        Returns:
            Processed response with metadata
        """
        try:
            # Build prompt with history
            history_text = ""
            for msg in conversation_history:
                role = msg.get('role', 'user')
                content = msg.get('content', '')
                history_text += f"{role.upper()}: {content}\n"
            
            # Add context if provided
            context_text = ""
            if context:
                context_text = self._format_context(context)
                context_text = f"\nAdditional context:\n{context_text}\n"
            
            # Build complete prompt
            full_prompt = f"""
Previous conversation:
{history_text}
{context_text}
USER: {query}

ASSISTANT: """
            
            response = self.model.generate_content(full_prompt)
            content = response.text if response.text else "I apologize, but I couldn't generate a response."
            
            return {
                'response': content,
                'model': self.model_name,
                'provider': self.provider,
                'token_usage': {
                    'total_tokens': len(full_prompt.split()) + len(content.split())
                },
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            return self.handle_error(e, query)

    def summarize_text(self, text: str, max_length: int = 500) -> str:
        """
        Summarize a long text
        
        Args:
            text: Text to summarize
            max_length: Maximum length of summary
            
        Returns:
            Summarized text
        """
        try:
            prompt = f"""
            Please provide a concise summary of the following text in no more than {max_length} characters:
            
            {text}
            
            Summary:
            """
            
            response = self.model.generate_content(prompt)
            summary = response.text if response.text else text[:max_length]
            
            return summary.strip()
            
        except Exception as e:
            logging.error(f"Error summarizing text: {e}")
            return text[:max_length] + "..." if len(text) > max_length else text

    def extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """
        Extract keywords from text
        
        Args:
            text: Input text
            max_keywords: Maximum number of keywords
            
        Returns:
            List of extracted keywords
        """
        try:
            prompt = f"""
            Extract the {max_keywords} most important keywords or key phrases from the following text.
            Return them as a comma-separated list:
            
            {text}
            
            Keywords:
            """
            
            response = self.model.generate_content(prompt)
            
            if response.text:
                keywords_str = response.text.strip()
                keywords = [kw.strip() for kw in keywords_str.split(',')]
                return keywords[:max_keywords]
            else:
                return []
            
        except Exception as e:
            logging.error(f"Error extracting keywords: {e}")
            return []

    def refine_response(self, original_response: str, 
                       refinement_instructions: str) -> str:
        """
        Refine an existing response based on instructions
        
        Args:
            original_response: The original response to refine
            refinement_instructions: Instructions for refinement
            
        Returns:
            Refined response
        """
        try:
            prompt = f"""
            Original Response:
            {original_response}
            
            Refinement Instructions:
            {refinement_instructions}
            
            Please provide the refined response:
            """
            
            response = self.model.generate_content(prompt)
            return response.text.strip() if response.text else original_response
            
        except Exception as e:
            logging.error(f"Error refining response: {e}")
            return original_response

    def _format_context(self, context: List[Dict]) -> str:
        """Format context documents for inclusion in prompt"""
        context_parts = []
        for i, doc in enumerate(context, 1):
            text = doc.get('text', '')
            source = doc.get('source', f'Document {i}')
            context_parts.append(f"Source {i} ({source}): {text}")
        
        return "\n\n".join(context_parts)

    def handle_error(self, error: Exception, query: str = "") -> Dict[str, Any]:
        """
        Handle LLM processing errors
        
        Args:
            error: The exception that occurred
            query: The original query (for logging)
            
        Returns:
            Error response dictionary
        """
        error_msg = str(error)
        logging.error(f"Gemini processing error: {error_msg}")
        if query:
            logging.error(f"Query: {query[:100]}...")
        
        # Determine error type and provide appropriate response
        if "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
            response = "I'm experiencing high demand right now. Please try again in a moment."
        elif "api key" in error_msg.lower():
            response = "There's an issue with the AI service configuration. Please contact support."
        elif "content" in error_msg.lower() and "safety" in error_msg.lower():
            response = "I cannot provide a response to this query due to content safety policies."
        else:
            response = "I'm having trouble processing your request right now. Please try again later."
        
        return {
            'response': response,
            'error': True,
            'error_type': type(error).__name__,
            'error_message': error_msg,
            'timestamp': datetime.now().isoformat()
        }

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get LLM processing statistics
        
        Returns:
            Statistics dictionary
        """
        return {
            'total_queries': self.query_count,
            'total_tokens_used': self.total_tokens_used,
            'model_name': self.model_name,
            'provider': self.provider,
            'avg_tokens_per_query': self.total_tokens_used / max(self.query_count, 1),
            'max_tokens': self.max_tokens,
            'temperature': self.temperature
        }