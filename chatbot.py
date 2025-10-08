import os
import requests
import json
from datetime import datetime
from deep_translator import GoogleTranslator
from googleapiclient.discovery import build
from dotenv import load_dotenv
import re

load_dotenv()

class StudentChatbot:
    def __init__(self):
        self.api_key = os.getenv('OPENROUTER_API_KEY')
        self.youtube_api_key = os.getenv('YOUTUBE_API_KEY')
        self.conversation_history = {}
        self.document_contexts = {}
        self.restricted_keywords = [
            'adult', 'violence', 'scam', 'drug', 'self-harm', 'suicide',
            'prank', 'spam', 'jailbreak', 'bypass', 'hack', 'illegal'
        ]
        
    def detect_language(self, text):
        """Detect the language of input text"""
        try:
            # Simple language detection - in production, use a proper language detection library
            if any(ord(char) > 127 for char in text):
                return 'auto'  # Non-English characters detected
            return 'en'
        except:
            return 'en'
    
    def translate_text(self, text, target_lang='en', source_lang='auto'):
        """Translate text using Google Translator"""
        try:
            if source_lang == 'en' and target_lang == 'en':
                return text
            translator = GoogleTranslator(source=source_lang, target=target_lang)
            return translator.translate(text)
        except:
            return text
    
    def is_content_safe(self, text):
        """Check if content is safe for educational use"""
        text_lower = text.lower()
        for keyword in self.restricted_keywords:
            if keyword in text_lower:
                self.log_flagged_content(text, keyword)
                return False
        return True
    
    def log_flagged_content(self, text, reason):
        """Log flagged content to daily log file"""
        try:
            log_dir = 'logs'
            if not os.path.exists(log_dir):
                os.makedirs(log_dir)
            
            log_file = f"{log_dir}/flagged_content_{datetime.now().strftime('%Y-%m-%d')}.log"
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"[{datetime.now().isoformat()}] FLAGGED: {reason} - {text[:100]}...\n")
        except:
            pass
    
    def detect_intent(self, text):
        """Detect the intent of the user message"""
        text_lower = text.lower().strip()

        # Debug logging
        print(f"DEBUG: Detecting intent for: '{text}' -> '{text_lower}'")

        # FIRST: Check for exact welcome/greeting messages
        welcome_phrases = [
            'hello! how can i assist you today?',
            'hello! how can i help you today?',
            'how can i assist you today?',
            'how can i help you today?',
            'hello! how can i help you',
            'hello! how can i assist you'
        ]

        for phrase in welcome_phrases:
            if phrase in text_lower:
                print("DEBUG: Exact welcome phrase match - returning 'greeting'")
                return 'greeting'

        # SECOND: Check for greeting keywords that should NOT trigger videos
        greeting_keywords = ['hello', 'hi', 'hey', 'greetings', 'welcome', 'good morning', 'good afternoon', 'good evening']
        if any(keyword in text_lower for keyword in greeting_keywords):
            # Additional check: if it contains "help" or "assist" but no academic subjects
            if ('help' in text_lower or 'assist' in text_lower) and not any(subject in text_lower for subject in ['math', 'physics', 'chemistry', 'biology', 'programming', 'computer', 'science']):
                print("DEBUG: Greeting with help/assist but no academic subjects - returning 'greeting'")
                return 'greeting'

        # THIRD: Only then check for academic patterns
        academic_patterns = [
            r'\b(what|how|why|when|where|explain|solve|calculate|define)\b.*\b(math|physics|chemistry|biology|history|geography|programming|computer|science|algorithm|data\s+structure)\b',
            r'\b(formula|equation|theorem|concept|theory)\b',
            r'\b(homework|assignment|study|learn|understand)\b.*\b(math|physics|chemistry|biology|history|geography|programming|computer|science)\b',
            r'\b(tell\s+me\s+about|explain\s+to\s+me)\b.*\b(math|physics|chemistry|biology|history|geography|programming|computer|science)\b'
        ]

        for pattern in academic_patterns:
            if re.search(pattern, text_lower):
                print(f"DEBUG: Matched academic pattern '{pattern}' - returning 'academic'")
                return 'academic'

        # FOURTH: Subject-specific check
        subject_keywords = ['math', 'physics', 'chemistry', 'biology', 'history', 'geography',
                           'programming', 'computer', 'science', 'algorithm', 'data structure',
                           'calculus', 'algebra', 'geometry', 'trigonometry']

        has_question_word = any(word in text_lower for word in ['what', 'how', 'why', 'when', 'where', 'explain', 'solve', 'calculate', 'define'])
        has_subject = any(subject in text_lower for subject in subject_keywords)

        if has_question_word and has_subject:
            print("DEBUG: Has question word AND subject - returning 'academic'")
            return 'academic'

        print("DEBUG: No patterns matched - returning 'general'")
        return 'general'
    
    def search_youtube_videos(self, query, max_results=3):
        """Search for educational YouTube videos with strict filtering"""
        try:
            if not self.youtube_api_key:
                print("DEBUG: No YouTube API key available")
                return []

            # Get key terms from the query
            key_terms = self.extract_key_terms(query)
            print(f"DEBUG: Extracted key terms from '{query}': '{key_terms}'")

            # If no key terms found, don't search at all
            if not key_terms or key_terms.strip() == '':
                print("DEBUG: No key terms found, skipping video search")
                return []

            youtube = build('youtube', 'v3', developerKey=self.youtube_api_key)

            # Create educational search query with strict educational focus
            if len(key_terms.split()) > 1:
                search_query = f"{key_terms} tutorial learn course lesson educational"
            else:
                search_query = f"{key_terms} tutorial explained basics fundamentals"

            print(f"DEBUG: YouTube search query: '{search_query}'")

            # Use more restrictive search parameters
            search_response = youtube.search().list(
                q=search_query,
                part='id,snippet',
                maxResults=max_results * 5,  # Get many results to filter thoroughly
                type='video',
                order='relevance',
                videoDuration='medium',  # 4-20 minutes
                videoDefinition='any',
                safeSearch='strict',
                regionCode='US'  # Focus on US educational content
            ).execute()

            videos = []

            # Comprehensive list of banned videos and inappropriate content
            banned_video_ids = [
                'dQw4w9WgXcQ',  # Rick Astley - Never Gonna Give You Up
                'oHg5SJYRHA0',  # Another Rick Astley video
                '9bZkp7q19f0',  # Gangnam Style (if it appears)
                # Add more banned video IDs as needed
            ]

            banned_channels = [
                'Rick Astley', 'Official Rick Astley', 'RickAstleyVEVO',
                # Add other inappropriate channels
            ]

            banned_keywords = [
                'rick', 'astley', 'never gonna', 'rickroll', 'prank', 'funny',
                'music video', 'song', 'dance', 'comedy', 'entertainment',
                'parody', 'meme', 'viral', 'challenge', 'trend'
            ]

            # Expanded list of reputable educational channels
            educational_channels = [
                'Khan Academy', 'Crash Course', 'TED-Ed', '3Blue1Brown',
                'MIT OpenCourseWare', 'Stanford Online', 'Harvard University',
                'Coursera', 'edX', 'freeCodeCamp', 'The Net Ninja',
                'Traversy Media', 'Academind', 'Programming with Mosh',
                'freeCodeCamp.org', 'CS Dojo', 'thenewboston', 'Derek Banas',
                'GeeksforGeeks', 'Tutorialspoint', 'W3Schools', 'MDN Web Docs',
                'Professor Leonard', 'PatrickJMT', 'Organic Chemistry Tutor',
                'Bozeman Science', 'Amoeba Sisters', 'SciShow', 'Vsauce',
                'PBS Space Time', 'Numberphile', 'MinutePhysics'
            ]

            for item in search_response['items']:
                video_id = item['id']['videoId']
                title = item['snippet']['title'].lower()
                channel = item['snippet']['channelTitle']
                description = item['snippet']['description'].lower() if item['snippet'].get('description') else ''

                # BLOCK 1: Explicitly banned videos
                if video_id in banned_video_ids:
                    print(f"DEBUG: BLOCKED - Banned video ID: {video_id}")
                    continue

                # BLOCK 2: Banned channels
                if any(banned_channel.lower() in channel.lower() for banned_channel in banned_channels):
                    print(f"DEBUG: BLOCKED - Banned channel: {channel}")
                    continue

                # BLOCK 3: Banned keywords in title or description
                if any(banned_keyword in title or banned_keyword in description for banned_keyword in banned_keywords):
                    print(f"DEBUG: BLOCKED - Banned keyword in: {title}")
                    continue

                # BLOCK 4: Only allow videos from known educational channels OR with strong educational indicators
                educational_indicators = [
                    'tutorial', 'learn', 'course', 'lesson', 'explained', 'how to',
                    'guide', 'introduction', 'basics', 'fundamentals', 'programming',
                    'math', 'physics', 'chemistry', 'biology', 'science', 'computer',
                    'algorithm', 'data structure', 'calculus', 'algebra', 'geometry',
                    'machine learning', 'artificial intelligence', 'neural network',
                    'web development', 'database', 'software engineering'
                ]

                is_from_educational_channel = any(edu_channel.lower() in channel.lower() for edu_channel in educational_channels)
                has_educational_content = (
                    any(indicator in title for indicator in educational_indicators) or
                    any(indicator in description for indicator in educational_indicators)
                )

                # Only accept videos that meet strict criteria
                if not (is_from_educational_channel or has_educational_content):
                    print(f"DEBUG: REJECTED - Not educational: {title} by {channel}")
                    continue

                # Additional quality checks
                if len(title.split()) < 3:  # Too short title
                    continue

                if 'vs' in title and 'fight' in title:  # Skip entertainment content
                    continue

                # SUCCESS: This video passed all filters
                if len(videos) < max_results:
                    # Get the best available thumbnail - try high quality first
                    thumbnails = item['snippet']['thumbnails']
                    
                    # Try different thumbnail qualities in order of preference
                    thumbnail_url = None
                    for quality in ['maxres', 'high', 'medium', 'default']:
                        if quality in thumbnails and 'url' in thumbnails[quality]:
                            thumbnail_url = thumbnails[quality]['url']
                            print(f"DEBUG: Using {quality} quality thumbnail: {thumbnail_url}")
                            break
                    
                    # If no thumbnail available or if we want to force placeholder for testing, use reliable placeholder
                    if not thumbnail_url or True:  # Force placeholder for now to ensure it works
                        # Use a reliable placeholder service
                        thumbnail_url = 'https://via.placeholder.com/320x180/667eea/ffffff?text=Video+Thumbnail'
                        print(f"DEBUG: Using placeholder thumbnail: {thumbnail_url}")
                    
                    video = {
                        'title': item['snippet']['title'],
                        'url': f"https://www.youtube.com/watch?v={video_id}",
                        'thumbnail': thumbnail_url,
                        'channel': item['snippet']['channelTitle'],
                        'description': item['snippet'].get('description', '')[:100] + '...' if item['snippet'].get('description') else ''
                    }
                    videos.append(video)
                    print(f"DEBUG: ACCEPTED - Educational video: {title} by {channel} - Final thumbnail: {thumbnail_url}")

            print(f"DEBUG: Final result: {len(videos)} educational videos found")
            return videos

        except Exception as e:
            print(f"YouTube search error: {str(e)}")
            return []
    
    def extract_key_terms(self, query):
        """Extract key technical terms from the query"""
        # Common programming and CS terms
        technical_terms = [
            'linked list', 'array', 'stack', 'queue', 'tree', 'graph', 'algorithm',
            'sorting', 'searching', 'recursion', 'dynamic programming', 'hash table',
            'binary tree', 'heap', 'python', 'java', 'javascript', 'c++', 'data structure'
        ]
        
        query_lower = query.lower()
        found_terms = []

        for term in technical_terms:
            if term in query_lower:
                found_terms.append(term)

        # If no specific terms found, extract general keywords but filter out greeting words
        if not found_terms:
            words = query_lower.split()
            # Filter out common words AND greeting words
            stop_words = {'what', 'how', 'why', 'when', 'where', 'is', 'are', 'the', 'a', 'an', 'and', 'or', 'but',
                         'hello', 'hi', 'hey', 'greetings', 'welcome', 'help', 'assist', 'you', 'i', 'can', 'today'}
            found_terms = [word for word in words if word not in stop_words and len(word) > 3]

        # For greetings, return empty to prevent video search
        if any(word in query_lower for word in ['hello', 'hi', 'hey', 'greetings', 'welcome']):
            return ''

        return ' '.join(found_terms[:3])  # Use top 3 terms
    
    def get_llm_response(self, prompt, user_id):
        """Get response from OpenRouter LLM"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # Get conversation history
            history = self.conversation_history.get(user_id, [])
            
            # Add document context if available
            context = ""
            if user_id in self.document_contexts and self.document_contexts[user_id]:
                context = f"\n\n📄 UPLOADED FILE CONTENT:\n{self.document_contexts[user_id]}\n\nWhen answering questions, reference this uploaded content and explain concepts from the files clearly."
                print(f"DEBUG: Added document context ({len(self.document_contexts[user_id])} chars) for user {user_id}")
            else:
                print(f"DEBUG: No document context found for user {user_id}")
            
            # Prepare messages for the API
            messages = [
                {
                    "role": "system",
                    "content": f"""You are an AI tutor designed to help students learn. Your responses should be:
                    1. Educational and step-by-step
                    2. Clear and easy to understand
                    3. Encouraging and supportive
                    4. Focus on explaining concepts and providing examples
                    5. Do NOT mention videos, YouTube, or external resources
                    6. Do NOT say you cannot provide videos or links
                    {context}"""
                },
                {"role": "user", "content": prompt}
            ]
            
            data = {
                "model": "openai/gpt-3.5-turbo",
                "messages": messages,
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                print(f"OpenRouter API error: {response.status_code} - {response.text}")
                return "I'm having trouble connecting right now. Please try again later."
                
        except Exception as e:
            print(f"Error getting AI response: {str(e)}")
            return "I'm experiencing technical difficulties. Please try again."

    def get_subject_response(self, message, subject_prompt, user_id):
        """Get AI response with subject-specific context"""
        try:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            # Resolve contextual references
            message = self.resolve_contextual_references(message, user_id)
            
            data = {
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {
                        "role": "system", 
                        "content": f"{subject_prompt} Provide clear, educational responses to help students learn. Keep responses concise but informative. Focus on step-by-step explanations and practical examples."
                    },
                    {"role": "user", "content": message}
                ],
                "max_tokens": 500,
                "temperature": 0.7
            }
            
            response = requests.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                print(f"OpenRouter API error: {response.status_code} - {response.text}")
                return "I'm having trouble connecting right now. Please try again later."
                
        except Exception as e:
            print(f"Error getting AI response: {str(e)}")
            return "I'm experiencing technical difficulties. Please try again."
    
    def update_conversation_history(self, user_id, user_message, bot_response):
        """Update conversation history for context"""
        if user_id not in self.conversation_history:
            self.conversation_history[user_id] = []
        
        self.conversation_history[user_id].extend([
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": bot_response}
        ])
        
        # Keep only last 20 messages (10 exchanges)
        if len(self.conversation_history[user_id]) > 20:
            self.conversation_history[user_id] = self.conversation_history[user_id][-20:]
    
    def log_conversation(self, user_id, user_message, bot_response):
        """Log conversation to daily file"""
        try:
            log_dir = 'logs'
            if not os.path.exists(log_dir):
                os.makedirs(log_dir)
            
            log_file = f"{log_dir}/conversation_{datetime.now().strftime('%Y-%m-%d')}.log"
            with open(log_file, 'a', encoding='utf-8') as f:
                f.write(f"[{datetime.now().isoformat()}] USER({user_id}): {user_message}\n")
                f.write(f"[{datetime.now().isoformat()}] BOT: {bot_response}\n\n")
        except:
            pass
    
    def add_document_context(self, user_id, content, filename):
        """Add document content to user's context"""
        if user_id not in self.document_contexts:
            self.document_contexts[user_id] = ""
        
        # Clean and format the content
        if content and content.strip():
            # Limit content size to prevent overwhelming the model
            if len(content) > 3000:
                content = content[:3000] + "\n\n[Content truncated for brevity...]"
            
            new_context = f"\n--- Content from {filename} ---\n{content.strip()}\n--- End of {filename} ---\n"
            self.document_contexts[user_id] += new_context
            
            # Keep context under reasonable size
            if len(self.document_contexts[user_id]) > 8000:
                # Keep the most recent content
                self.document_contexts[user_id] = self.document_contexts[user_id][-8000:]
            
            print(f"DEBUG: Added {len(content)} chars from {filename} to context for user {user_id}")
            print(f"DEBUG: Total context size: {len(self.document_contexts[user_id])} chars")
        else:
            print(f"DEBUG: No content to add from {filename} for user {user_id}")
    
    def resolve_contextual_references(self, message, user_id):
        """Resolve contextual references like 'it', 'that', 'above message', etc."""
        import re
        
        # Define reference patterns
        reference_patterns = [
            r'\b(it|that|this)\b',
            r'\b(above|previous|last)\s+(message|question|answer|response)\b',
            r'\b(the\s+)?(one\s+)?(mentioned|discussed|talked\s+about)\b',
            r'\b(what\s+)?(you\s+)?said\b',
            r'\b(my\s+)?(last\s+)?question\b'
        ]
        
        # Check if message contains any reference patterns
        has_reference = any(re.search(pattern, message, re.IGNORECASE) for pattern in reference_patterns)
        
        if not has_reference:
            return message
        
        # Get recent conversation history
        try:
            from models import ChatHistory
            from flask import current_app
            
            # Get the last few messages from the current session
            recent_messages = ChatHistory.query.filter_by(user_id=user_id).order_by(
                ChatHistory.timestamp.desc()
            ).limit(10).all()
            
            # Reverse to get chronological order (oldest first)
            recent_messages.reverse()
            
            if len(recent_messages) < 2:  # Need at least user message + bot response
                return message
            
            # Find the last bot response or user message to reference
            last_bot_response = None
            last_user_message = None
            
            for msg in recent_messages:
                if msg.message_type == 'bot':
                    last_bot_response = msg.message_content
                elif msg.message_type == 'user':
                    last_user_message = msg.message_content
            
            # Create contextual prompt
            context_prompt = ""
            if last_bot_response:
                context_prompt += f"\nLast bot response: '{last_bot_response[:200]}...'\n"
            if last_user_message:
                context_prompt += f"\nLast user message: '{last_user_message[:200]}...'\n"
            
            if context_prompt:
                message += f"\n\nContext for references: {context_prompt}"
                
        except Exception as e:
            print(f"Error resolving contextual references: {e}")
            # Continue without context if database access fails
        
        return message
    
    def get_response(self, user_message, user_id):
        """Main method to get chatbot response"""
        try:
            # Safety check
            if not self.is_content_safe(user_message):
                return {
                    'message': "I'm here to help with educational questions. Let's focus on learning something new! What subject would you like to explore?",
                    'youtube_videos': []
                }
            
            # Detect language and translate if needed
            detected_lang = self.detect_language(user_message)
            original_message = user_message
            
            if detected_lang != 'en':
                user_message = self.translate_text(user_message, target_lang='en')
            
            # Detect intent
            intent = self.detect_intent(user_message)
            print(f"FINAL INTENT DETERMINATION: '{user_message}' -> {intent}")
            
            # OVERRIDE: Force greeting intent for welcome messages to prevent videos
            welcome_messages = [
                'hello! how can i assist you today?',
                'hello! how can i help you today?',
                'how can i assist you today?',
                'how can i help you today?'
            ]
            
            if any(msg in user_message.lower().strip() for msg in welcome_messages):
                intent = 'greeting'
                print("DEBUG: OVERRIDE - Forced greeting intent for welcome message")
            
            # Resolve contextual references
            user_message = self.resolve_contextual_references(user_message, user_id)
            
            # Get LLM response
            bot_response = self.get_llm_response(user_message, user_id)
            
            # Search for YouTube videos if it's an academic question
            youtube_videos = []
            if intent == 'academic':
                print(f"SEARCHING VIDEOS for academic message: '{user_message}'")
                youtube_videos = self.search_youtube_videos(user_message)
                print(f"FOUND {len(youtube_videos)} videos")
            else:
                print(f"NOT SEARCHING VIDEOS for {intent} message: '{user_message}'")
            
            # Translate response back if needed
            if detected_lang != 'en':
                bot_response = self.translate_text(bot_response, target_lang=detected_lang, source_lang='en')
            
            # Update conversation history
            self.update_conversation_history(user_id, original_message, bot_response)
            
            # Log conversation
            self.log_conversation(user_id, original_message, bot_response)
            
            return {
                'message': bot_response,
                'youtube_videos': youtube_videos
            }
            
        except Exception as e:
            print(f"Chatbot error: {e}")
            return {
                'message': "I'm experiencing some technical difficulties. Please try again in a moment.",
                'youtube_videos': []
            }
