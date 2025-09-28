"""
LLM Service for integrating with multiple AI providers.
Supports OpenAI, Anthropic, Cohere, and Azure OpenAI.
"""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Union
from enum import Enum

import openai
import anthropic
import cohere
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import structlog

from app.core.config import settings
from app.schemas.analysis import AnalysisType, LLMProvider

logger = structlog.get_logger()


class LLMService:
    """Service for managing multiple LLM providers."""
    
    def __init__(self):
        self.openai_client = None
        self.anthropic_client = None
        self.cohere_client = None
        self._initialize_clients()
    
    def _initialize_clients(self):
        """Initialize LLM client connections."""
        try:
            # OpenAI client
            if settings.OPENAI_API_KEY:
                openai.api_key = settings.OPENAI_API_KEY
                self.openai_client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
                logger.info("OpenAI client initialized")
            
            # Anthropic client
            if settings.ANTHROPIC_API_KEY:
                self.anthropic_client = anthropic.AsyncAnthropic(
                    api_key=settings.ANTHROPIC_API_KEY
                )
                logger.info("Anthropic client initialized")
            
            # Cohere client
            if settings.COHERE_API_KEY:
                self.cohere_client = cohere.AsyncClient(api_key=settings.COHERE_API_KEY)
                logger.info("Cohere client initialized")
                
        except Exception as e:
            logger.error("Failed to initialize LLM clients", error=str(e))
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((openai.RateLimitError, openai.APITimeoutError))
    )
    async def generate_completion(
        self,
        provider: str,
        model: str,
        prompt: str,
        max_tokens: int = 1000,
        temperature: float = 0.7,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate completion using specified LLM provider.
        
        Args:
            provider: LLM provider (openai, anthropic, cohere)
            model: Model name
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional model-specific parameters
            
        Returns:
            Completion result with metadata
        """
        start_time = time.time()
        
        try:
            if provider == LLMProvider.OPENAI.value:
                result = await self._openai_completion(
                    model=model,
                    prompt=prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    **kwargs
                )
            elif provider == LLMProvider.ANTHROPIC.value:
                result = await self._anthropic_completion(
                    model=model,
                    prompt=prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    **kwargs
                )
            elif provider == LLMProvider.COHERE.value:
                result = await self._cohere_completion(
                    model=model,
                    prompt=prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    **kwargs
                )
            else:
                raise ValueError(f"Unsupported provider: {provider}")
            
            # Add metadata
            result["processing_time"] = int((time.time() - start_time) * 1000)
            result["provider"] = provider
            result["model"] = model
            
            return result
            
        except Exception as e:
            logger.error(
                "LLM completion failed",
                provider=provider,
                model=model,
                error=str(e),
                exc_info=True
            )
            raise
    
    async def _openai_completion(
        self,
        model: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate completion using OpenAI."""
        if not self.openai_client:
            raise ValueError("OpenAI client not initialized")
        
        response = await self.openai_client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        return {
            "text": response.choices[0].message.content,
            "tokens_used": response.usage.total_tokens,
            "finish_reason": response.choices[0].finish_reason,
            "model": response.model
        }
    
    async def _anthropic_completion(
        self,
        model: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate completion using Anthropic."""
        if not self.anthropic_client:
            raise ValueError("Anthropic client not initialized")
        
        response = await self.anthropic_client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )
        
        return {
            "text": response.content[0].text,
            "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
            "finish_reason": response.stop_reason,
            "model": response.model
        }
    
    async def _cohere_completion(
        self,
        model: str,
        prompt: str,
        max_tokens: int,
        temperature: float,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate completion using Cohere."""
        if not self.cohere_client:
            raise ValueError("Cohere client not initialized")
        
        response = await self.cohere_client.generate(
            model=model,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            **kwargs
        )
        
        return {
            "text": response.generations[0].text,
            "tokens_used": response.meta.billed_units.input_tokens + response.meta.billed_units.output_tokens,
            "finish_reason": "stop",
            "model": model
        }
    
    async def analyze_document(
        self,
        analysis_type: str,
        content: str,
        provider: str = LLMProvider.OPENAI.value,
        model: str = "gpt-3.5-turbo",
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze document content using specified analysis type.
        
        Args:
            analysis_type: Type of analysis to perform
            content: Document content to analyze
            provider: LLM provider to use
            model: Model to use
            **kwargs: Additional parameters
            
        Returns:
            Analysis result
        """
        # Generate analysis prompt based on type
        prompt = self._generate_analysis_prompt(analysis_type, content)
        
        # Generate completion
        result = await self.generate_completion(
            provider=provider,
            model=model,
            prompt=prompt,
            **kwargs
        )
        
        # Process result based on analysis type
        processed_result = self._process_analysis_result(analysis_type, result)
        
        return processed_result
    
    def _generate_analysis_prompt(self, analysis_type: str, content: str) -> str:
        """Generate analysis prompt based on type."""
        prompts = {
            AnalysisType.SUMMARIZATION.value: f"""
            Please provide a comprehensive summary of the following document:
            
            {content}
            
            The summary should be clear, concise, and capture the main points and key insights.
            """,
            
            AnalysisType.QUESTION_ANSWERING.value: f"""
            Please analyze the following document and provide detailed answers to any questions that might arise:
            
            {content}
            
            Focus on extracting key information and providing comprehensive answers.
            """,
            
            AnalysisType.TRANSLATION.value: f"""
            Please translate the following document to English (if not already in English):
            
            {content}
            
            Maintain the original meaning and tone while ensuring accuracy.
            """,
            
            AnalysisType.SENTIMENT_ANALYSIS.value: f"""
            Please analyze the sentiment of the following document:
            
            {content}
            
            Provide a sentiment score (positive, negative, neutral) and explain your reasoning.
            """,
            
            AnalysisType.KEYWORD_EXTRACTION.value: f"""
            Please extract the most important keywords and key phrases from the following document:
            
            {content}
            
            Focus on terms that best represent the document's content and themes.
            """,
            
            AnalysisType.CLASSIFICATION.value: f"""
            Please classify the following document into appropriate categories:
            
            {content}
            
            Provide the main category and subcategories with confidence scores.
            """
        }
        
        return prompts.get(analysis_type, f"Please analyze the following document:\n\n{content}")
    
    def _process_analysis_result(self, analysis_type: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """Process analysis result based on type."""
        processed = {
            "analysis_type": analysis_type,
            "result_text": result["text"],
            "confidence_score": self._calculate_confidence_score(result),
            "metadata": {
                "tokens_used": result.get("tokens_used", 0),
                "processing_time": result.get("processing_time", 0),
                "provider": result.get("provider"),
                "model": result.get("model"),
                "finish_reason": result.get("finish_reason")
            }
        }
        
        # Add type-specific processing
        if analysis_type == AnalysisType.SENTIMENT_ANALYSIS.value:
            processed["sentiment"] = self._extract_sentiment(result["text"])
        elif analysis_type == AnalysisType.KEYWORD_EXTRACTION.value:
            processed["keywords"] = self._extract_keywords(result["text"])
        elif analysis_type == AnalysisType.CLASSIFICATION.value:
            processed["categories"] = self._extract_categories(result["text"])
        
        return processed
    
    def _calculate_confidence_score(self, result: Dict[str, Any]) -> int:
        """Calculate confidence score based on result quality."""
        # Simple confidence calculation based on finish reason and length
        base_score = 80
        
        if result.get("finish_reason") == "stop":
            base_score += 10
        elif result.get("finish_reason") == "length":
            base_score += 5
        
        # Adjust based on response length
        text_length = len(result.get("text", ""))
        if text_length > 100:
            base_score += 5
        elif text_length < 20:
            base_score -= 10
        
        return min(100, max(0, base_score))
    
    def _extract_sentiment(self, text: str) -> Dict[str, Any]:
        """Extract sentiment information from text."""
        # Simple sentiment extraction (in production, use a proper NLP library)
        positive_words = ["good", "great", "excellent", "positive", "happy", "satisfied"]
        negative_words = ["bad", "terrible", "awful", "negative", "sad", "disappointed"]
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        
        if positive_count > negative_count:
            sentiment = "positive"
            score = min(100, 50 + (positive_count - negative_count) * 10)
        elif negative_count > positive_count:
            sentiment = "negative"
            score = min(100, 50 + (negative_count - positive_count) * 10)
        else:
            sentiment = "neutral"
            score = 50
        
        return {"sentiment": sentiment, "score": score}
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction (in production, use spaCy or similar)
        import re
        
        # Remove common stop words
        stop_words = {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by"}
        
        # Extract words
        words = re.findall(r'\b\w+\b', text.lower())
        
        # Filter and count
        word_counts = {}
        for word in words:
            if word not in stop_words and len(word) > 3:
                word_counts[word] = word_counts.get(word, 0) + 1
        
        # Return top keywords
        return sorted(word_counts.keys(), key=lambda x: word_counts[x], reverse=True)[:10]
    
    def _extract_categories(self, text: str) -> List[Dict[str, Any]]:
        """Extract categories from text."""
        # Simple category extraction (in production, use proper classification)
        categories = []
        
        # Look for category indicators in the text
        if "research" in text.lower():
            categories.append({"name": "Research", "confidence": 85})
        if "analysis" in text.lower():
            categories.append({"name": "Analysis", "confidence": 80})
        if "report" in text.lower():
            categories.append({"name": "Report", "confidence": 75})
        
        return categories[:3]  # Return top 3 categories
