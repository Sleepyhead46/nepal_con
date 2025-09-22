import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json
import re

class ResponseGenerator:
    def __init__(self, llm_processor, max_context_length: int = 4000):
        """
        Initialize response generator
        
        Args:
            llm_processor: LLM processor instance for generating responses
            max_context_length: Maximum length of context to include
        """
        self.llm_processor = llm_processor
        self.max_context_length = max_context_length
        self.response_count = 0
        self.response_templates = {
            'default': self._generate_default_response,
            'legal': self._generate_legal_response,
            'factual': self._generate_factual_response,
            'summary': self._generate_summary_response
        }

    def generate_response(self, query: str, retrieved_info: List[Dict], 
                         response_type: str = "default", 
                         include_sources: bool = True) -> Dict[str, Any]:
        """
        Generate a final response based on the query and retrieved information
        
        Args:
            query: The user's original query
            retrieved_info: List of retrieved document chunks with metadata
            response_type: Type of response to generate
            include_sources: Whether to include source citations
            
        Returns:
            Dictionary containing response and metadata
        """
        try:
            self.response_count += 1
            start_time = datetime.now()
            
            # Filter and rank retrieved information
            relevant_context = self._filter_and_rank_context(retrieved_info)
            
            # Truncate context if too long
            truncated_context = self._truncate_context(relevant_context)
            
            # Generate response using appropriate template
            generator_func = self.response_templates.get(response_type, self._generate_default_response)
            response_data = generator_func(query, truncated_context)
            
            # Add sources if requested
            if include_sources and truncated_context:
                response_data['sources'] = self._extract_sources(truncated_context)
            
            # Add metadata
            response_data.update({
                'query': query,
                'response_type': response_type,
                'context_chunks_used': len(truncated_context),
                'total_chunks_available': len(retrieved_info),
                'generation_time': (datetime.now() - start_time).total_seconds(),
                'timestamp': datetime.now().isoformat(),
                'include_sources': include_sources
            })
            
            logging.info(f"Generated {response_type} response for query: {query[:50]}...")
            return response_data
            
        except Exception as e:
            logging.error(f"Error generating response: {e}")
            return self._generate_error_response(query, str(e))

    def _generate_default_response(self, query: str, context: List[Dict]) -> Dict[str, Any]:
        """Generate a standard comprehensive response"""
        try:
            # Use LLM processor to generate response
            llm_result = self.llm_processor.process_query(
                query=query,
                context=context,
                prompt_type="default"
            )
            
            response_text = llm_result.get('response', '')
            
            # Post-process response
            formatted_response = self._post_process_response(response_text, context)
            
            return {
                'response': formatted_response,
                'confidence_score': self._calculate_confidence_score(context),
                'llm_metadata': llm_result
            }
            
        except Exception as e:
            logging.error(f"Error in default response generation: {e}")
            return self._generate_fallback_response(query, context)

    def _generate_legal_response(self, query: str, context: List[Dict]) -> Dict[str, Any]:
        """Generate a legal-focused response with proper citations"""
        try:
            llm_result = self.llm_processor.process_query(
                query=query,
                context=context,
                prompt_type="legal"
            )
            
            response_text = llm_result.get('response', '')
            
            # Add legal disclaimers
            legal_disclaimer = "\n\nDisclaimer: This information is for educational purposes only and should not be considered as legal advice."
            formatted_response = response_text + legal_disclaimer
            
            return {
                'response': formatted_response,
                'confidence_score': self._calculate_confidence_score(context),
                'legal_sources': self._extract_legal_sources(context),
                'llm_metadata': llm_result
            }
            
        except Exception as e:
            logging.error(f"Error in legal response generation: {e}")
            return self._generate_fallback_response(query, context)

    def _generate_factual_response(self, query: str, context: List[Dict]) -> Dict[str, Any]:
        """Generate a purely factual response based on available context"""
        try:
            llm_result = self.llm_processor.process_query(
                query=query,
                context=context,
                prompt_type="factual"
            )
            
            response_text = llm_result.get('response', '')
            
            # Verify factual accuracy
            fact_check_score = self._verify_factual_accuracy(response_text, context)
            
            return {
                'response': response_text,
                'confidence_score': self._calculate_confidence_score(context),
                'fact_check_score': fact_check_score,
                'llm_metadata': llm_result
            }
            
        except Exception as e:
            logging.error(f"Error in factual response generation: {e}")
            return self._generate_fallback_response(query, context)

    def _generate_summary_response(self, query: str, context: List[Dict]) -> Dict[str, Any]:
        """Generate a concise summary response"""
        try:
            # Combine context for summary
            combined_text = "\n".join([doc.get('text', '') for doc in context])
            summary = self.llm_processor.summarize_text(combined_text, max_length=500)
            
            return {
                'response': summary,
                'confidence_score': self._calculate_confidence_score(context),
                'summary_length': len(summary),
                'original_length': len(combined_text)
            }
            
        except Exception as e:
            logging.error(f"Error in summary response generation: {e}")
            return self._generate_fallback_response(query, context)

    def _filter_and_rank_context(self, retrieved_info: List[Dict]) -> List[Dict]:
        """Filter and rank context based on relevance and quality"""
        if not retrieved_info:
            return []
        
        # Sort by relevance score
        sorted_context = sorted(
            retrieved_info, 
            key=lambda x: x.get('score', 0), 
            reverse=True
        )
        
        # Filter out very low relevance items
        min_score = 0.3
        filtered_context = [
            doc for doc in sorted_context 
            if doc.get('score', 0) >= min_score
        ]
        
        # Limit to top results
        return filtered_context[:10]

    def _truncate_context(self, context: List[Dict]) -> List[Dict]:
        """Truncate context to fit within max length"""
        truncated = []
        current_length = 0
        
        for doc in context:
            text = doc.get('text', '')
            if current_length + len(text) <= self.max_context_length:
                truncated.append(doc)
                current_length += len(text)
            else:
                # Try to include partial text
                remaining_space = self.max_context_length - current_length
                if remaining_space > 100:  # Only if significant space remains
                    partial_doc = doc.copy()
                    partial_doc['text'] = text[:remaining_space] + "..."
                    truncated.append(partial_doc)
                break
        
        return truncated

    def _post_process_response(self, response_text: str, context: List[Dict]) -> str:
        """Post-process the generated response for better formatting"""
        # Clean up extra whitespace
        response = ' '.join(response_text.split())
        
        # Add paragraph breaks for better readability
        sentences = response.split('. ')
        if len(sentences) > 3:
            # Group sentences into paragraphs
            paragraphs = []
            current_paragraph = []
            
            for sentence in sentences:
                current_paragraph.append(sentence)
                if len(current_paragraph) >= 3:  # 3 sentences per paragraph
                    paragraphs.append('. '.join(current_paragraph) + '.')
                    current_paragraph = []
            
            # Add remaining sentences
            if current_paragraph:
                paragraphs.append('. '.join(current_paragraph) + '.')
            
            response = '\n\n'.join(paragraphs)
        
        return response

    def _calculate_confidence_score(self, context: List[Dict]) -> float:
        """Calculate confidence score based on context quality"""
        if not context:
            return 0.0
        
        # Average relevance score
        avg_score = sum(doc.get('score', 0) for doc in context) / len(context)
        
        # Boost confidence if multiple sources agree
        text_similarity = self._calculate_text_similarity(context)
        
        # Context length factor
        total_length = sum(len(doc.get('text', '')) for doc in context)
        length_factor = min(total_length / 1000, 1.0)  # Normalize to 1000 chars
        
        # Combined confidence score
        confidence = (avg_score * 0.5) + (text_similarity * 0.3) + (length_factor * 0.2)
        return min(confidence, 1.0)

    def _calculate_text_similarity(self, context: List[Dict]) -> float:
        """Calculate similarity between context pieces (simplified)"""
        if len(context) < 2:
            return 1.0
        
        # Simple word overlap calculation
        all_texts = [doc.get('text', '').lower() for doc in context]
        word_sets = [set(text.split()) for text in all_texts]
        
        if not word_sets or not any(word_sets):
            return 0.0
        
        # Calculate average pairwise similarity
        similarities = []
        for i in range(len(word_sets)):
            for j in range(i + 1, len(word_sets)):
                if word_sets[i] and word_sets[j]:
                    intersection = len(word_sets[i] & word_sets[j])
                    union = len(word_sets[i] | word_sets[j])
                    similarity = intersection / union if union > 0 else 0
                    similarities.append(similarity)
        
        return sum(similarities) / len(similarities) if similarities else 0.0

    def _verify_factual_accuracy(self, response: str, context: List[Dict]) -> float:
        """Verify factual accuracy of response against context (simplified)"""
        # This is a simplified version - in practice, you'd use more sophisticated fact-checking
        context_text = ' '.join([doc.get('text', '') for doc in context]).lower()
        response_lower = response.lower()
        
        # Extract key claims from response (simplified)
        response_words = set(response_lower.split())
        context_words = set(context_text.split())
        
        # Calculate overlap
        overlap = len(response_words & context_words)
        total_response_words = len(response_words)
        
        return overlap / total_response_words if total_response_words > 0 else 0.0

    def _extract_sources(self, context: List[Dict]) -> List[Dict]:
        """Extract source information from context"""
        sources = []
        for doc in context:
            source_info = {
                'source': doc.get('source', 'Unknown'),
                'page_number': doc.get('page_number', ''),
                'chunk_id': doc.get('chunk_id', ''),
                'relevance_score': doc.get('score', 0.0)
            }
            
            # Add metadata if available
            metadata = doc.get('metadata', {})
            if metadata:
                source_info['metadata'] = metadata
            
            sources.append(source_info)
        
        return sources

    def _extract_legal_sources(self, context: List[Dict]) -> List[Dict]:
        """Extract legal-specific source information"""
        legal_sources = []
        for doc in context:
            source_info = {
                'document': doc.get('source', 'Unknown'),
                'section': doc.get('metadata', {}).get('section', ''),
                'article': doc.get('metadata', {}).get('article', ''),
                'page': doc.get('page_number', ''),
                'relevance': doc.get('score', 0.0)
            }
            legal_sources.append(source_info)
        
        return legal_sources

    def _generate_fallback_response(self, query: str, context: List[Dict]) -> Dict[str, Any]:
        """Generate a fallback response when LLM processing fails"""
        if context:
            # Create a simple response from context
            top_context = context[0]
            response = f"Based on the available information: {top_context.get('text', '')[:500]}..."
        else:
            response = "I don't have enough information to provide a comprehensive answer to your query."
        
        return {
            'response': response,
            'confidence_score': 0.3,
            'fallback': True
        }

    def _generate_error_response(self, query: str, error_message: str) -> Dict[str, Any]:
        """Generate an error response"""
        return {
            'response': "I encountered an error while processing your query. Please try again.",
            'error': True,
            'error_message': error_message,
            'query': query,
            'confidence_score': 0.0,
            'timestamp': datetime.now().isoformat()
        }

    def format_response(self, response_data: Dict[str, Any], 
                       format_type: str = "markdown") -> str:
        """
        Format the response for different output types
        
        Args:
            response_data: Response data dictionary
            format_type: Output format ("markdown", "html", "plain")
            
        Returns:
            Formatted response string
        """
        response_text = response_data.get('response', '')
        sources = response_data.get('sources', [])
        confidence = response_data.get('confidence_score', 0.0)
        
        if format_type == "markdown":
            return self._format_markdown(response_text, sources, confidence)
        elif format_type == "html":
            return self._format_html(response_text, sources, confidence)
        else:
            return self._format_plain(response_text, sources, confidence)

    def _format_markdown(self, response: str, sources: List[Dict], confidence: float) -> str:
        """Format response as Markdown"""
        formatted = f"## Response\n\n{response}\n\n"
        
        if sources:
            formatted += "## Sources\n\n"
            for i, source in enumerate(sources, 1):
                source_name = source.get('source', 'Unknown')
                page = source.get('page_number', '')
                score = source.get('relevance_score', 0.0)
                
                formatted += f"{i}. **{source_name}**"
                if page:
                    formatted += f" (Page {page})"
                formatted += f" - Relevance: {score:.2f}\n"
        
        formatted += f"\n---\n*Confidence Score: {confidence:.2f}*"
        return formatted

    def _format_html(self, response: str, sources: List[Dict], confidence: float) -> str:
        """Format response as HTML"""
        html = f"<div class='rag-response'>"
        html += f"<h2>Response</h2><p>{response}</p>"
        
        if sources:
            html += "<h3>Sources</h3><ol>"
            for source in sources:
                source_name = source.get('source', 'Unknown')
                page = source.get('page_number', '')
                score = source.get('relevance_score', 0.0)
                
                html += f"<li><strong>{source_name}</strong>"
                if page:
                    html += f" (Page {page})"
                html += f" - Relevance: {score:.2f}</li>"
            html += "</ol>"
        
        html += f"<p><em>Confidence Score: {confidence:.2f}</em></p></div>"
        return html

    def _format_plain(self, response: str, sources: List[Dict], confidence: float) -> str:
        """Format response as plain text"""
        formatted = f"Response:\n{response}\n\n"
        
        if sources:
            formatted += "Sources:\n"
            for i, source in enumerate(sources, 1):
                source_name = source.get('source', 'Unknown')
                page = source.get('page_number', '')
                score = source.get('relevance_score', 0.0)
                
                formatted += f"{i}. {source_name}"
                if page:
                    formatted += f" (Page {page})"
                formatted += f" - Relevance: {score:.2f}\n"
        
        formatted += f"\nConfidence Score: {confidence:.2f}"
        return formatted

    def get_statistics(self) -> Dict[str, Any]:
        """Get response generation statistics"""
        return {
            'total_responses_generated': self.response_count,
            'max_context_length': self.max_context_length,
            'available_response_types': list(self.response_templates.keys()),
            'llm_stats': self.llm_processor.get_statistics() if hasattr(self.llm_processor, 'get_statistics') else {}
        }