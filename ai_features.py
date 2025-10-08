"""
Advanced AI Features for CLARIFAI Educational Platform
Includes adaptive learning, content generation, and intelligent recommendations
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from models import db, User, Subject, LearningPath, LearningModule, PathEnrollment, ModuleCompletion, SkillMastery, AIInsight, LearningAnalytics

class AdaptiveLearningEngine:
    """AI-powered adaptive learning system"""
    
    def __init__(self):
        self.learning_styles = ['visual', 'auditory', 'kinesthetic', 'reading']
        self.difficulty_levels = ['beginner', 'intermediate', 'advanced']
    
    def detect_learning_style(self, user_id: int) -> str:
        """Detect user's preferred learning style based on activity patterns"""
        # Analyze user's interaction patterns
        analytics = LearningAnalytics.query.filter_by(user_id=user_id).all()
        
        if not analytics:
            return random.choice(self.learning_styles)
        
        # Simple heuristic based on content preferences
        video_watch_time = sum(a.videos_watched for a in analytics)
        reading_time = sum(a.study_time_minutes for a in analytics if a.study_time_minutes > 0)
        
        if video_watch_time > reading_time * 2:
            return 'visual'
        elif reading_time > video_watch_time * 2:
            return 'reading'
        else:
            return 'kinesthetic'
    
    def create_personalized_learning_path(self, user_id: int, subject_id: int, goals: List[str]) -> LearningPath:
        """Create a personalized learning path based on user profile and goals"""
        
        # Get user's current skill level
        skill_mastery = SkillMastery.query.filter_by(user_id=user_id, subject_id=subject_id).first()
        current_level = skill_mastery.mastery_level if skill_mastery else 0.0
        
        # Determine difficulty level
        if current_level < 0.3:
            difficulty = 'beginner'
        elif current_level < 0.7:
            difficulty = 'intermediate'
        else:
            difficulty = 'advanced'
        
        # Create learning path
        path = LearningPath(
            name=f"Personalized {Subject.query.get(subject_id).name} Path",
            description=f"AI-generated learning path tailored to your goals: {', '.join(goals)}",
            subject_id=subject_id,
            difficulty_level=difficulty,
            estimated_duration=self._estimate_duration(goals, difficulty),
            prerequisites=self._get_prerequisites(subject_id, difficulty),
            learning_objectives=goals,
            is_ai_generated=True
        )
        
        db.session.add(path)
        db.session.commit()
        
        # Generate modules for the path
        self._generate_learning_modules(path.id, goals, difficulty)
        
        return path
    
    def _estimate_duration(self, goals: List[str], difficulty: str) -> int:
        """Estimate learning path duration in hours"""
        base_hours = len(goals) * 2  # 2 hours per goal
        
        if difficulty == 'beginner':
            return base_hours
        elif difficulty == 'intermediate':
            return int(base_hours * 1.5)
        else:
            return base_hours * 2
    
    def _get_prerequisites(self, subject_id: int, difficulty: str) -> List[str]:
        """Get prerequisites for a learning path"""
        subject = Subject.query.get(subject_id)
        
        prerequisites = {
            'mathematics': {
                'beginner': ['Basic arithmetic', 'Algebra basics'],
                'intermediate': ['Algebra', 'Geometry', 'Trigonometry'],
                'advanced': ['Calculus', 'Linear algebra', 'Statistics']
            },
            'computer-science': {
                'beginner': ['Basic computer skills', 'Logical thinking'],
                'intermediate': ['Programming basics', 'Data structures'],
                'advanced': ['Advanced algorithms', 'System design', 'Database design']
            }
        }
        
        return prerequisites.get(subject.slug, {}).get(difficulty, [])
    
    def _generate_learning_modules(self, path_id: int, goals: List[str], difficulty: str):
        """Generate learning modules for a path"""
        module_types = ['video', 'reading', 'quiz', 'practice', 'project']
        
        for i, goal in enumerate(goals):
            # Create modules for each goal
            for j, module_type in enumerate(module_types[:3]):  # Limit to 3 modules per goal
                module = LearningModule(
                    path_id=path_id,
                    title=f"{goal} - {module_type.title()} Module",
                    description=f"Learn {goal} through {module_type}",
                    module_type=module_type,
                    duration_minutes=30 if module_type == 'video' else 20,
                    order_index=i * 3 + j,
                    is_required=True
                )
                db.session.add(module)
        
        db.session.commit()
    
    def adjust_difficulty(self, user_id: int, subject_id: int, performance_score: float):
        """Adjust learning difficulty based on performance"""
        skill_mastery = SkillMastery.query.filter_by(user_id=user_id, subject_id=subject_id).first()
        
        if not skill_mastery:
            skill_mastery = SkillMastery(
                user_id=user_id,
                subject_id=subject_id,
                skill_name=Subject.query.get(subject_id).name.lower()
            )
            db.session.add(skill_mastery)
        
        # Update mastery level based on performance
        if performance_score > 0.8:
            skill_mastery.mastery_level = min(1.0, skill_mastery.mastery_level + 0.1)
        elif performance_score < 0.5:
            skill_mastery.mastery_level = max(0.0, skill_mastery.mastery_level - 0.05)
        
        skill_mastery.total_attempts += 1
        if performance_score > 0.7:
            skill_mastery.correct_answers += 1
        
        db.session.commit()

class AIContentGenerator:
    """AI-powered content generation system"""
    
    def __init__(self):
        self.question_templates = {
            'mathematics': [
                "What is the {concept} of {example}?",
                "Solve for x: {equation}",
                "Calculate the {operation} of {values}",
                "Explain the difference between {concept1} and {concept2}"
            ],
            'computer-science': [
                "Write a function that {task}",
                "What is the time complexity of {algorithm}?",
                "Explain how {concept} works in {language}",
                "Debug this code: {code_snippet}"
            ],
            'physics': [
                "Calculate the {quantity} when {conditions}",
                "What happens to {object} when {force} is applied?",
                "Explain the principle of {law}",
                "Derive the formula for {concept}"
            ]
        }
    
    def generate_quiz_questions(self, subject_id: int, topic: str, difficulty: str, count: int = 5) -> List[Dict]:
        """Generate AI quiz questions for a specific topic"""
        subject = Subject.query.get(subject_id)
        questions = []
        
        templates = self.question_templates.get(subject.slug, self.question_templates['mathematics'])
        
        for i in range(count):
            template = random.choice(templates)
            
            # Generate question content based on topic
            question_text = self._fill_template(template, topic, difficulty)
            options = self._generate_options(topic, difficulty)
            correct_answer = random.choice(['A', 'B', 'C', 'D'])
            explanation = self._generate_explanation(topic, correct_answer)
            
            questions.append({
                'question_text': question_text,
                'option_a': options[0],
                'option_b': options[1],
                'option_c': options[2],
                'option_d': options[3],
                'correct_answer': correct_answer,
                'explanation': explanation
            })
        
        return questions
    
    def _fill_template(self, template: str, topic: str, difficulty: str) -> str:
        """Fill question template with topic-specific content"""
        # Simple template filling - in production, use more sophisticated NLP
        replacements = {
            '{concept}': topic,
            '{example}': f"example in {topic}",
            '{equation}': f"2x + 5 = 15",
            '{operation}': 'sum',
            '{values}': '5 and 10',
            '{concept1}': f"{topic} A",
            '{concept2}': f"{topic} B",
            '{task}': f"performs {topic}",
            '{algorithm}': f"{topic} algorithm",
            '{language}': 'Python',
            '{code_snippet}': f"def {topic}(): pass",
            '{quantity}': topic,
            '{conditions}': f"given conditions",
            '{object}': f"{topic} object",
            '{force}': 'external force',
            '{law}': f"{topic} law"
        }
        
        question = template
        for placeholder, replacement in replacements.items():
            question = question.replace(placeholder, replacement)
        
        return question
    
    def _generate_options(self, topic: str, difficulty: str) -> List[str]:
        """Generate multiple choice options"""
        # Simple option generation - in production, use AI to generate realistic options
        correct_option = f"Correct answer for {topic}"
        wrong_options = [
            f"Incorrect option 1 for {topic}",
            f"Incorrect option 2 for {topic}",
            f"Incorrect option 3 for {topic}"
        ]
        
        options = [correct_option] + wrong_options
        random.shuffle(options)
        return options
    
    def _generate_explanation(self, topic: str, correct_answer: str) -> str:
        """Generate explanation for the correct answer"""
        return f"This is the correct answer because it properly addresses the {topic} concept. The other options contain common misconceptions or errors."
    
    def generate_study_summary(self, content: str, topic: str) -> str:
        """Generate AI study summary from content"""
        # Simple summarization - in production, use advanced NLP models
        sentences = content.split('.')
        key_sentences = sentences[:3]  # Take first 3 sentences as summary
        
        summary = '. '.join(key_sentences)
        if not summary.endswith('.'):
            summary += '.'
        
        return f"Summary for {topic}: {summary}"
    
    def generate_practice_problems(self, subject_id: int, topic: str, difficulty: str, count: int = 3) -> List[Dict]:
        """Generate practice problems for a topic"""
        problems = []
        
        for i in range(count):
            problem = {
                'title': f"{topic} Practice Problem {i+1}",
                'description': f"Solve this {difficulty} level problem related to {topic}",
                'problem_text': f"Given the following scenario related to {topic}, solve the problem step by step.",
                'hints': [
                    f"Consider the basic principles of {topic}",
                    f"Think about the {difficulty} level approach",
                    "Check your work for common mistakes"
                ],
                'solution_steps': [
                    f"Step 1: Identify the key concepts of {topic}",
                    f"Step 2: Apply the appropriate {difficulty} method",
                    "Step 3: Verify your solution"
                ],
                'difficulty': difficulty,
                'estimated_time': 15 if difficulty == 'beginner' else 25
            }
            problems.append(problem)
        
        return problems

class IntelligentRecommendationEngine:
    """AI-powered recommendation system"""
    
    def __init__(self):
        self.recommendation_types = ['content', 'study_group', 'mentor', 'career_path', 'challenge']
    
    def get_personalized_recommendations(self, user_id: int) -> Dict[str, List[Dict]]:
        """Get personalized recommendations for a user"""
        recommendations = {}
        
        # Get user's learning analytics
        analytics = LearningAnalytics.query.filter_by(user_id=user_id).order_by(LearningAnalytics.date.desc()).limit(30).all()
        
        if not analytics:
            return self._get_default_recommendations()
        
        # Analyze learning patterns
        learning_patterns = self._analyze_learning_patterns(analytics)
        
        # Generate recommendations based on patterns
        recommendations['content'] = self._recommend_content(user_id, learning_patterns)
        recommendations['study_groups'] = self._recommend_study_groups(user_id, learning_patterns)
        recommendations['career_paths'] = self._recommend_career_paths(user_id, learning_patterns)
        recommendations['challenges'] = self._recommend_challenges(user_id, learning_patterns)
        
        return recommendations
    
    def _analyze_learning_patterns(self, analytics: List[LearningAnalytics]) -> Dict[str, Any]:
        """Analyze user's learning patterns"""
        total_study_time = sum(a.study_time_minutes for a in analytics)
        total_questions = sum(a.questions_asked for a in analytics)
        total_quizzes = sum(a.quizzes_completed for a in analytics)
        
        # Calculate learning velocity
        if total_study_time > 0:
            learning_velocity = sum(a.points_earned for a in analytics) / total_study_time
        else:
            learning_velocity = 0
        
        # Identify preferred subjects
        subject_activity = {}
        for a in analytics:
            if a.subject_id:
                subject_activity[a.subject_id] = subject_activity.get(a.subject_id, 0) + a.study_time_minutes
        
        preferred_subject = max(subject_activity.items(), key=lambda x: x[1])[0] if subject_activity else None
        
        return {
            'total_study_time': total_study_time,
            'total_questions': total_questions,
            'total_quizzes': total_quizzes,
            'learning_velocity': learning_velocity,
            'preferred_subject': preferred_subject,
            'activity_level': 'high' if total_study_time > 300 else 'medium' if total_study_time > 100 else 'low'
        }
    
    def _recommend_content(self, user_id: int, patterns: Dict[str, Any]) -> List[Dict]:
        """Recommend educational content"""
        recommendations = []
        
        # Recommend based on preferred subject
        if patterns['preferred_subject']:
            subject = Subject.query.get(patterns['preferred_subject'])
            recommendations.append({
                'type': 'video',
                'title': f"Advanced {subject.name} Concepts",
                'description': f"Based on your interest in {subject.name}",
                'url': f"/subjects/{subject.slug}",
                'reason': f"You've spent {patterns['total_study_time']} minutes studying {subject.name}"
            })
        
        # Recommend based on learning velocity
        if patterns['learning_velocity'] > 2:
            recommendations.append({
                'type': 'challenge',
                'title': 'Speed Learning Challenge',
                'description': 'Test your fast learning abilities',
                'url': '/challenges/speed',
                'reason': 'You have a high learning velocity!'
            })
        
        return recommendations
    
    def _recommend_study_groups(self, user_id: int, patterns: Dict[str, Any]) -> List[Dict]:
        """Recommend study groups"""
        # Simple recommendation logic
        return [{
            'name': 'Advanced Learners Group',
            'description': 'For students with high learning velocity',
            'member_count': 15,
            'subject': 'Mixed',
            'reason': 'Based on your learning patterns'
        }]
    
    def _recommend_career_paths(self, user_id: int, patterns: Dict[str, Any]) -> List[Dict]:
        """Recommend career paths"""
        from models import CareerPath
        
        career_paths = CareerPath.query.limit(3).all()
        recommendations = []
        
        for career in career_paths:
            recommendations.append({
                'name': career.name,
                'description': career.description,
                'salary_range': career.salary_range,
                'growth_projection': career.growth_projection,
                'reason': 'Based on your learning interests'
            })
        
        return recommendations
    
    def _recommend_challenges(self, user_id: int, patterns: Dict[str, Any]) -> List[Dict]:
        """Recommend challenges"""
        return [{
            'title': 'Weekly Learning Challenge',
            'description': 'Complete 5 quizzes this week',
            'difficulty': 'medium',
            'reward': '200 points',
            'reason': 'Based on your quiz completion rate'
        }]
    
    def _get_default_recommendations(self) -> Dict[str, List[Dict]]:
        """Get default recommendations for new users"""
        return {
            'content': [{
                'type': 'tutorial',
                'title': 'Getting Started Guide',
                'description': 'Learn how to use the platform effectively',
                'url': '/tutorials/getting-started',
                'reason': 'Welcome to the platform!'
            }],
            'study_groups': [],
            'career_paths': [],
            'challenges': []
        }

class AIInsightGenerator:
    """Generate AI insights and recommendations"""
    
    def __init__(self):
        self.insight_types = ['learning_pattern', 'weakness', 'strength', 'recommendation']
    
    def generate_insights(self, user_id: int) -> List[AIInsight]:
        """Generate AI insights for a user"""
        insights = []
        
        # Get user's learning data
        analytics = LearningAnalytics.query.filter_by(user_id=user_id).all()
        skill_masteries = SkillMastery.query.filter_by(user_id=user_id).all()
        
        if not analytics:
            return insights
        
        # Generate different types of insights
        insights.extend(self._analyze_learning_patterns(user_id, analytics))
        insights.extend(self._identify_weaknesses(user_id, skill_masteries))
        insights.extend(self._identify_strengths(user_id, skill_masteries))
        insights.extend(self._generate_recommendations(user_id, analytics))
        
        return insights
    
    def _analyze_learning_patterns(self, user_id: int, analytics: List[LearningAnalytics]) -> List[AIInsight]:
        """Analyze and generate insights about learning patterns"""
        insights = []
        
        # Analyze study time patterns
        study_times = [a.study_time_minutes for a in analytics if a.study_time_minutes > 0]
        if study_times:
            avg_study_time = sum(study_times) / len(study_times)
            
            if avg_study_time > 60:
                insight = AIInsight(
                    user_id=user_id,
                    insight_type='strength',
                    title='Consistent Study Habits',
                    description=f'You maintain an average study time of {avg_study_time:.1f} minutes per session, showing excellent dedication.',
                    confidence_score=0.8,
                    data_points={'avg_study_time': avg_study_time, 'sessions_analyzed': len(study_times)},
                    action_suggestions=['Continue your current study schedule', 'Consider longer study sessions for complex topics']
                )
                insights.append(insight)
        
        return insights
    
    def _identify_weaknesses(self, user_id: int, skill_masteries: List[SkillMastery]) -> List[AIInsight]:
        """Identify learning weaknesses"""
        insights = []
        
        for mastery in skill_masteries:
            if mastery.mastery_level < 0.3 and mastery.total_attempts > 5:
                subject = Subject.query.get(mastery.subject_id)
                insight = AIInsight(
                    user_id=user_id,
                    insight_type='weakness',
                    title=f'Struggling with {subject.name}',
                    description=f'Your mastery level in {subject.name} is {mastery.mastery_level:.1%}, indicating areas for improvement.',
                    confidence_score=0.7,
                    data_points={'mastery_level': mastery.mastery_level, 'attempts': mastery.total_attempts},
                    action_suggestions=[
                        f'Focus more study time on {subject.name}',
                        'Seek help from study groups or mentors',
                        'Try different learning approaches'
                    ]
                )
                insights.append(insight)
        
        return insights
    
    def _identify_strengths(self, user_id: int, skill_masteries: List[SkillMastery]) -> List[AIInsight]:
        """Identify learning strengths"""
        insights = []
        
        for mastery in skill_masteries:
            if mastery.mastery_level > 0.8:
                subject = Subject.query.get(mastery.subject_id)
                insight = AIInsight(
                    user_id=user_id,
                    insight_type='strength',
                    title=f'Excel in {subject.name}',
                    description=f'You have achieved {mastery.mastery_level:.1%} mastery in {subject.name}, showing strong understanding.',
                    confidence_score=0.9,
                    data_points={'mastery_level': mastery.mastery_level, 'correct_answers': mastery.correct_answers},
                    action_suggestions=[
                        f'Consider mentoring others in {subject.name}',
                        'Explore advanced topics in this area',
                        'Share your knowledge with the community'
                    ]
                )
                insights.append(insight)
        
        return insights
    
    def _generate_recommendations(self, user_id: int, analytics: List[LearningAnalytics]) -> List[AIInsight]:
        """Generate personalized recommendations"""
        insights = []
        
        # Analyze recent activity
        recent_analytics = analytics[-7:] if len(analytics) >= 7 else analytics
        recent_study_time = sum(a.study_time_minutes for a in recent_analytics)
        
        if recent_study_time < 100:  # Less than 100 minutes in a week
            insight = AIInsight(
                user_id=user_id,
                insight_type='recommendation',
                title='Increase Study Time',
                description='Your recent study time has been lower than usual. Consider setting daily study goals.',
                confidence_score=0.6,
                data_points={'recent_study_time': recent_study_time, 'days_analyzed': len(recent_analytics)},
                action_suggestions=[
                    'Set a daily study goal of 30 minutes',
                    'Use the study streak feature to stay motivated',
                    'Join a study group for accountability'
                ]
            )
            insights.append(insight)
        
        return insights
