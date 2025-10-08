"""
Advanced Analytics Engine for CLARIFAI Educational Platform
Includes learning analytics, predictive insights, and performance tracking
"""

import json
import statistics
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from models import db, User, Subject, LearningAnalytics, SkillMastery, QuizAttempt, ChallengeParticipant, StudyGroupMember, PathEnrollment, ModuleCompletion

class LearningAnalyticsEngine:
    """Advanced learning analytics and insights"""
    
    def __init__(self):
        self.metrics = ['study_time', 'questions_asked', 'quizzes_completed', 'points_earned', 'retention_rate']
        self.time_periods = ['daily', 'weekly', 'monthly', 'yearly']
    
    def track_learning_activity(self, user_id: int, subject_id: int, activity_type: str, 
                               duration_minutes: int = 0, points_earned: int = 0) -> LearningAnalytics:
        """Track a learning activity"""
        
        today = datetime.utcnow().date()
        
        # Get or create today's analytics record
        analytics = LearningAnalytics.query.filter_by(
            user_id=user_id, subject_id=subject_id, date=today
        ).first()
        
        if not analytics:
            analytics = LearningAnalytics(
                user_id=user_id,
                subject_id=subject_id,
                date=today
            )
            db.session.add(analytics)
        
        # Update metrics based on activity type
        if activity_type == 'study':
            analytics.study_time_minutes += duration_minutes
        elif activity_type == 'question':
            analytics.questions_asked += 1
        elif activity_type == 'quiz':
            analytics.quizzes_completed += 1
        elif activity_type == 'video':
            analytics.videos_watched += 1
        elif activity_type == 'upload':
            analytics.files_uploaded += 1
        
        analytics.points_earned += points_earned
        
        # Calculate learning velocity
        if analytics.study_time_minutes > 0:
            analytics.learning_velocity = analytics.points_earned / analytics.study_time_minutes
        
        db.session.commit()
        return analytics
    
    def get_user_analytics(self, user_id: int, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive user analytics"""
        
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=days)
        
        analytics = LearningAnalytics.query.filter(
            LearningAnalytics.user_id == user_id,
            LearningAnalytics.date >= start_date,
            LearningAnalytics.date <= end_date
        ).all()
        
        if not analytics:
            return self._get_empty_analytics()
        
        # Calculate summary statistics
        total_study_time = sum(a.study_time_minutes for a in analytics)
        total_questions = sum(a.questions_asked for a in analytics)
        total_quizzes = sum(a.quizzes_completed for a in analytics)
        total_points = sum(a.points_earned for a in analytics)
        
        # Calculate averages
        avg_study_time = total_study_time / len(analytics) if analytics else 0
        avg_questions = total_questions / len(analytics) if analytics else 0
        avg_quizzes = total_quizzes / len(analytics) if analytics else 0
        
        # Calculate learning velocity
        learning_velocities = [a.learning_velocity for a in analytics if a.learning_velocity > 0]
        avg_learning_velocity = statistics.mean(learning_velocities) if learning_velocities else 0
        
        # Calculate retention rate (simplified)
        retention_rate = self._calculate_retention_rate(user_id, days)
        
        # Get subject breakdown
        subject_breakdown = self._get_subject_breakdown(analytics)
        
        # Get daily activity pattern
        daily_activity = self._get_daily_activity_pattern(analytics)
        
        # Get learning streaks
        current_streak = self._calculate_current_streak(user_id)
        longest_streak = self._calculate_longest_streak(user_id)
        
        return {
            'summary': {
                'total_study_time': total_study_time,
                'total_questions': total_questions,
                'total_quizzes': total_quizzes,
                'total_points': total_points,
                'avg_study_time': avg_study_time,
                'avg_questions': avg_questions,
                'avg_quizzes': avg_quizzes,
                'avg_learning_velocity': avg_learning_velocity,
                'retention_rate': retention_rate,
                'current_streak': current_streak,
                'longest_streak': longest_streak
            },
            'subject_breakdown': subject_breakdown,
            'daily_activity': daily_activity,
            'period': f"{days} days",
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat()
        }
    
    def _get_empty_analytics(self) -> Dict[str, Any]:
        """Return empty analytics structure"""
        return {
            'summary': {
                'total_study_time': 0,
                'total_questions': 0,
                'total_quizzes': 0,
                'total_points': 0,
                'avg_study_time': 0,
                'avg_questions': 0,
                'avg_quizzes': 0,
                'avg_learning_velocity': 0,
                'retention_rate': 0,
                'current_streak': 0,
                'longest_streak': 0
            },
            'subject_breakdown': [],
            'daily_activity': [],
            'period': '30 days',
            'start_date': (datetime.utcnow().date() - timedelta(days=30)).isoformat(),
            'end_date': datetime.utcnow().date().isoformat()
        }
    
    def _get_subject_breakdown(self, analytics: List[LearningAnalytics]) -> List[Dict]:
        """Get breakdown of activity by subject"""
        
        subject_stats = {}
        for a in analytics:
            if a.subject_id not in subject_stats:
                subject_stats[a.subject_id] = {
                    'study_time': 0,
                    'questions': 0,
                    'quizzes': 0,
                    'points': 0
                }
            
            subject_stats[a.subject_id]['study_time'] += a.study_time_minutes
            subject_stats[a.subject_id]['questions'] += a.questions_asked
            subject_stats[a.subject_id]['quizzes'] += a.quizzes_completed
            subject_stats[a.subject_id]['points'] += a.points_earned
        
        breakdown = []
        for subject_id, stats in subject_stats.items():
            subject = Subject.query.get(subject_id)
            if subject:
                breakdown.append({
                    'subject_id': subject_id,
                    'subject_name': subject.name,
                    'study_time': stats['study_time'],
                    'questions': stats['questions'],
                    'quizzes': stats['quizzes'],
                    'points': stats['points']
                })
        
        return sorted(breakdown, key=lambda x: x['points'], reverse=True)
    
    def _get_daily_activity_pattern(self, analytics: List[LearningAnalytics]) -> List[Dict]:
        """Get daily activity pattern"""
        
        daily_data = {}
        for a in analytics:
            date_str = a.date.isoformat()
            if date_str not in daily_data:
                daily_data[date_str] = {
                    'study_time': 0,
                    'questions': 0,
                    'quizzes': 0,
                    'points': 0
                }
            
            daily_data[date_str]['study_time'] += a.study_time_minutes
            daily_data[date_str]['questions'] += a.questions_asked
            daily_data[date_str]['quizzes'] += a.quizzes_completed
            daily_data[date_str]['points'] += a.points_earned
        
        return [{'date': date, **data} for date, data in daily_data.items()]
    
    def _calculate_retention_rate(self, user_id: int, days: int) -> float:
        """Calculate knowledge retention rate"""
        
        # Simplified retention calculation based on quiz performance over time
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        quiz_attempts = QuizAttempt.query.filter(
            QuizAttempt.user_id == user_id,
            QuizAttempt.completed_at >= start_date,
            QuizAttempt.completed_at <= end_date
        ).all()
        
        if not quiz_attempts:
            return 0.0
        
        # Calculate average score
        scores = [attempt.score / attempt.total_questions for attempt in quiz_attempts]
        return statistics.mean(scores) if scores else 0.0
    
    def _calculate_current_streak(self, user_id: int) -> int:
        """Calculate current learning streak"""
        
        # Get user's last activity
        user = User.query.get(user_id)
        if not user or not user.last_activity:
            return 0
        
        # Count consecutive days with activity
        current_date = datetime.utcnow().date()
        last_activity_date = user.last_activity.date()
        
        if (current_date - last_activity_date).days > 1:
            return 0
        
        streak = 0
        check_date = current_date
        
        while True:
            # Check if there's activity on this date
            has_activity = LearningAnalytics.query.filter_by(
                user_id=user_id, date=check_date
            ).first() is not None
            
            if has_activity:
                streak += 1
                check_date -= timedelta(days=1)
            else:
                break
        
        return streak
    
    def _calculate_longest_streak(self, user_id: int) -> int:
        """Calculate longest learning streak"""
        
        # Get all analytics records
        analytics = LearningAnalytics.query.filter_by(user_id=user_id).order_by(
            LearningAnalytics.date
        ).all()
        
        if not analytics:
            return 0
        
        longest_streak = 0
        current_streak = 0
        last_date = None
        
        for a in analytics:
            if last_date is None:
                current_streak = 1
            elif (a.date - last_date).days == 1:
                current_streak += 1
            else:
                longest_streak = max(longest_streak, current_streak)
                current_streak = 1
            
            last_date = a.date
        
        return max(longest_streak, current_streak)
    
    def get_skill_mastery_analytics(self, user_id: int) -> List[Dict]:
        """Get skill mastery analytics"""
        
        skill_masteries = SkillMastery.query.filter_by(user_id=user_id).all()
        mastery_data = []
        
        for mastery in skill_masteries:
            subject = Subject.query.get(mastery.subject_id)
            if subject:
                mastery_data.append({
                    'subject_id': mastery.subject_id,
                    'subject_name': subject.name,
                    'skill_name': mastery.skill_name,
                    'mastery_level': mastery.mastery_level,
                    'total_practice_time': mastery.total_practice_time,
                    'correct_answers': mastery.correct_answers,
                    'total_attempts': mastery.total_attempts,
                    'accuracy_rate': mastery.correct_answers / mastery.total_attempts if mastery.total_attempts > 0 else 0,
                    'streak_days': mastery.streak_days,
                    'last_practiced': mastery.last_practiced
                })
        
        return sorted(mastery_data, key=lambda x: x['mastery_level'], reverse=True)
    
    def get_learning_path_progress(self, user_id: int) -> List[Dict]:
        """Get learning path progress analytics"""
        
        enrollments = PathEnrollment.query.filter_by(user_id=user_id).all()
        progress_data = []
        
        for enrollment in enrollments:
            path = enrollment.path
            subject = Subject.query.get(path.subject_id)
            
            # Calculate completion rate
            total_modules = len(path.modules)
            completed_modules = ModuleCompletion.query.filter_by(
                user_id=user_id, module_id=path.modules[0].id if path.modules else None
            ).count() if path.modules else 0
            
            completion_rate = completed_modules / total_modules if total_modules > 0 else 0
            
            progress_data.append({
                'path_id': path.id,
                'path_name': path.name,
                'subject_name': subject.name if subject else 'Unknown',
                'progress_percentage': enrollment.progress_percentage,
                'completion_rate': completion_rate,
                'enrolled_at': enrollment.enrolled_at,
                'status': enrollment.status,
                'estimated_duration': path.estimated_duration
            })
        
        return progress_data

class PredictiveAnalyticsEngine:
    """Predictive analytics for learning outcomes"""
    
    def __init__(self):
        self.prediction_models = ['completion_probability', 'performance_prediction', 'dropout_risk']
    
    def predict_course_completion(self, user_id: int, path_id: int) -> Dict[str, Any]:
        """Predict probability of course completion"""
        
        enrollment = PathEnrollment.query.filter_by(user_id=user_id, path_id=path_id).first()
        if not enrollment:
            return {'probability': 0.0, 'confidence': 0.0, 'factors': []}
        
        # Get user's historical data
        user_analytics = self._get_user_historical_data(user_id)
        
        # Simple prediction model (in production, use ML models)
        factors = []
        probability = 0.5  # Base probability
        
        # Factor 1: Current progress
        if enrollment.progress_percentage > 0.5:
            probability += 0.2
            factors.append('Good progress so far')
        elif enrollment.progress_percentage < 0.1:
            probability -= 0.2
            factors.append('Low initial progress')
        
        # Factor 2: Learning velocity
        if user_analytics['avg_learning_velocity'] > 1.0:
            probability += 0.15
            factors.append('High learning velocity')
        elif user_analytics['avg_learning_velocity'] < 0.5:
            probability -= 0.15
            factors.append('Low learning velocity')
        
        # Factor 3: Consistency
        if user_analytics['current_streak'] > 7:
            probability += 0.1
            factors.append('Consistent learning habits')
        elif user_analytics['current_streak'] < 3:
            probability -= 0.1
            factors.append('Inconsistent learning habits')
        
        # Factor 4: Quiz performance
        if user_analytics['avg_quiz_score'] > 0.8:
            probability += 0.1
            factors.append('Strong quiz performance')
        elif user_analytics['avg_quiz_score'] < 0.6:
            probability -= 0.1
            factors.append('Weak quiz performance')
        
        probability = max(0.0, min(1.0, probability))
        confidence = 0.7  # Simplified confidence score
        
        return {
            'probability': probability,
            'confidence': confidence,
            'factors': factors,
            'recommendations': self._get_completion_recommendations(probability, factors)
        }
    
    def predict_performance(self, user_id: int, subject_id: int) -> Dict[str, Any]:
        """Predict user's performance in a subject"""
        
        # Get user's skill mastery in the subject
        skill_mastery = SkillMastery.query.filter_by(user_id=user_id, subject_id=subject_id).first()
        
        if not skill_mastery:
            return {'predicted_score': 0.5, 'confidence': 0.3, 'factors': ['No historical data']}
        
        # Simple performance prediction
        predicted_score = skill_mastery.mastery_level
        
        # Adjust based on learning velocity
        user_analytics = self._get_user_historical_data(user_id)
        if user_analytics['avg_learning_velocity'] > 1.0:
            predicted_score = min(1.0, predicted_score + 0.1)
        elif user_analytics['avg_learning_velocity'] < 0.5:
            predicted_score = max(0.0, predicted_score - 0.1)
        
        factors = [
            f"Current mastery level: {skill_mastery.mastery_level:.1%}",
            f"Practice time: {skill_mastery.total_practice_time} minutes",
            f"Accuracy rate: {skill_mastery.correct_answers / skill_mastery.total_attempts:.1%}" if skill_mastery.total_attempts > 0 else "No attempts yet"
        ]
        
        return {
            'predicted_score': predicted_score,
            'confidence': 0.8,
            'factors': factors,
            'recommendations': self._get_performance_recommendations(predicted_score)
        }
    
    def predict_dropout_risk(self, user_id: int) -> Dict[str, Any]:
        """Predict risk of user dropping out"""
        
        user_analytics = self._get_user_historical_data(user_id)
        
        risk_factors = []
        risk_score = 0.0
        
        # Factor 1: Recent activity
        if user_analytics['current_streak'] == 0:
            risk_score += 0.3
            risk_factors.append('No recent activity')
        elif user_analytics['current_streak'] < 3:
            risk_score += 0.1
            risk_factors.append('Low activity streak')
        
        # Factor 2: Learning velocity
        if user_analytics['avg_learning_velocity'] < 0.3:
            risk_score += 0.2
            risk_factors.append('Very low learning velocity')
        
        # Factor 3: Quiz performance
        if user_analytics['avg_quiz_score'] < 0.5:
            risk_score += 0.2
            risk_factors.append('Poor quiz performance')
        
        # Factor 4: Study time consistency
        if user_analytics['avg_study_time'] < 15:
            risk_score += 0.1
            risk_factors.append('Low study time')
        
        risk_score = min(1.0, risk_score)
        
        return {
            'risk_score': risk_score,
            'risk_level': self._get_risk_level(risk_score),
            'factors': risk_factors,
            'interventions': self._get_dropout_interventions(risk_score, risk_factors)
        }
    
    def _get_user_historical_data(self, user_id: int) -> Dict[str, Any]:
        """Get user's historical learning data"""
        
        # Get last 30 days of analytics
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=30)
        
        analytics = LearningAnalytics.query.filter(
            LearningAnalytics.user_id == user_id,
            LearningAnalytics.date >= start_date,
            LearningAnalytics.date <= end_date
        ).all()
        
        if not analytics:
            return {
                'avg_learning_velocity': 0.0,
                'current_streak': 0,
                'avg_quiz_score': 0.0,
                'avg_study_time': 0.0
            }
        
        # Calculate averages
        learning_velocities = [a.learning_velocity for a in analytics if a.learning_velocity > 0]
        avg_learning_velocity = statistics.mean(learning_velocities) if learning_velocities else 0.0
        
        # Get quiz scores
        quiz_attempts = QuizAttempt.query.filter(
            QuizAttempt.user_id == user_id,
            QuizAttempt.completed_at >= datetime.combine(start_date, datetime.min.time()),
            QuizAttempt.completed_at <= datetime.combine(end_date, datetime.max.time())
        ).all()
        
        quiz_scores = [attempt.score / attempt.total_questions for attempt in quiz_attempts]
        avg_quiz_score = statistics.mean(quiz_scores) if quiz_scores else 0.0
        
        # Get current streak
        user = User.query.get(user_id)
        current_streak = user.current_streak if user else 0
        
        # Get average study time
        study_times = [a.study_time_minutes for a in analytics if a.study_time_minutes > 0]
        avg_study_time = statistics.mean(study_times) if study_times else 0.0
        
        return {
            'avg_learning_velocity': avg_learning_velocity,
            'current_streak': current_streak,
            'avg_quiz_score': avg_quiz_score,
            'avg_study_time': avg_study_time
        }
    
    def _get_completion_recommendations(self, probability: float, factors: List[str]) -> List[str]:
        """Get recommendations to improve completion probability"""
        
        recommendations = []
        
        if probability < 0.6:
            recommendations.append("Set smaller, achievable daily goals")
            recommendations.append("Join a study group for accountability")
            recommendations.append("Schedule regular study sessions")
        
        if "Low learning velocity" in factors:
            recommendations.append("Try different learning methods (videos, reading, practice)")
            recommendations.append("Break down complex topics into smaller parts")
        
        if "Inconsistent learning habits" in factors:
            recommendations.append("Use the streak feature to build consistency")
            recommendations.append("Set up study reminders")
        
        return recommendations
    
    def _get_performance_recommendations(self, predicted_score: float) -> List[str]:
        """Get recommendations to improve performance"""
        
        recommendations = []
        
        if predicted_score < 0.6:
            recommendations.append("Focus on fundamental concepts first")
            recommendations.append("Practice more with quizzes and exercises")
            recommendations.append("Seek help from mentors or study groups")
        
        if predicted_score > 0.8:
            recommendations.append("Challenge yourself with advanced topics")
            recommendations.append("Consider mentoring other students")
            recommendations.append("Create content to share your knowledge")
        
        return recommendations
    
    def _get_risk_level(self, risk_score: float) -> str:
        """Get risk level description"""
        
        if risk_score < 0.3:
            return "Low"
        elif risk_score < 0.6:
            return "Medium"
        else:
            return "High"
    
    def _get_dropout_interventions(self, risk_score: float, factors: List[str]) -> List[str]:
        """Get interventions to prevent dropout"""
        
        interventions = []
        
        if risk_score > 0.5:
            interventions.append("Send motivational messages and reminders")
            interventions.append("Offer personalized study plans")
            interventions.append("Connect with peer mentors")
        
        if "No recent activity" in factors:
            interventions.append("Send re-engagement email with new content")
            interventions.append("Offer special challenges or rewards")
        
        if "Poor quiz performance" in factors:
            interventions.append("Provide additional learning resources")
            interventions.append("Offer one-on-one tutoring sessions")
        
        return interventions

class PerformanceBenchmarking:
    """Benchmark user performance against peers"""
    
    def __init__(self):
        self.benchmark_metrics = ['study_time', 'quiz_scores', 'learning_velocity', 'completion_rate']
    
    def benchmark_user_performance(self, user_id: int, subject_id: int = None) -> Dict[str, Any]:
        """Benchmark user performance against peers"""
        
        user_analytics = self._get_user_analytics(user_id, subject_id)
        peer_analytics = self._get_peer_analytics(subject_id)
        
        benchmarks = {}
        
        for metric in self.benchmark_metrics:
            user_value = user_analytics.get(metric, 0)
            peer_values = [p.get(metric, 0) for p in peer_analytics]
            
            if peer_values:
                peer_avg = statistics.mean(peer_values)
                peer_median = statistics.median(peer_values)
                percentile = self._calculate_percentile(user_value, peer_values)
                
                benchmarks[metric] = {
                    'user_value': user_value,
                    'peer_average': peer_avg,
                    'peer_median': peer_median,
                    'percentile': percentile,
                    'performance_level': self._get_performance_level(percentile)
                }
        
        return {
            'user_id': user_id,
            'subject_id': subject_id,
            'benchmarks': benchmarks,
            'overall_performance': self._calculate_overall_performance(benchmarks)
        }
    
    def _get_user_analytics(self, user_id: int, subject_id: int = None) -> Dict[str, float]:
        """Get user's analytics for benchmarking"""
        
        # Get last 30 days of data
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=30)
        
        query = LearningAnalytics.query.filter(
            LearningAnalytics.user_id == user_id,
            LearningAnalytics.date >= start_date,
            LearningAnalytics.date <= end_date
        )
        
        if subject_id:
            query = query.filter_by(subject_id=subject_id)
        
        analytics = query.all()
        
        if not analytics:
            return {'study_time': 0, 'quiz_scores': 0, 'learning_velocity': 0, 'completion_rate': 0}
        
        # Calculate metrics
        total_study_time = sum(a.study_time_minutes for a in analytics)
        total_quizzes = sum(a.quizzes_completed for a in analytics)
        
        # Get quiz scores
        quiz_attempts = QuizAttempt.query.filter(
            QuizAttempt.user_id == user_id,
            QuizAttempt.completed_at >= datetime.combine(start_date, datetime.min.time()),
            QuizAttempt.completed_at <= datetime.combine(end_date, datetime.max.time())
        ).all()
        
        quiz_scores = [attempt.score / attempt.total_questions for attempt in quiz_attempts]
        avg_quiz_score = statistics.mean(quiz_scores) if quiz_scores else 0.0
        
        # Calculate learning velocity
        learning_velocities = [a.learning_velocity for a in analytics if a.learning_velocity > 0]
        avg_learning_velocity = statistics.mean(learning_velocities) if learning_velocities else 0.0
        
        return {
            'study_time': total_study_time,
            'quiz_scores': avg_quiz_score,
            'learning_velocity': avg_learning_velocity,
            'completion_rate': total_quizzes / 30.0  # Quizzes per day
        }
    
    def _get_peer_analytics(self, subject_id: int = None) -> List[Dict[str, float]]:
        """Get peer analytics for comparison"""
        
        # Get all users' analytics (simplified - in production, use proper peer groups)
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=30)
        
        query = LearningAnalytics.query.filter(
            LearningAnalytics.date >= start_date,
            LearningAnalytics.date <= end_date
        )
        
        if subject_id:
            query = query.filter_by(subject_id=subject_id)
        
        analytics = query.all()
        
        # Group by user
        user_analytics = {}
        for a in analytics:
            if a.user_id not in user_analytics:
                user_analytics[a.user_id] = []
            user_analytics[a.user_id].append(a)
        
        peer_data = []
        for user_id, user_data in user_analytics.items():
            total_study_time = sum(a.study_time_minutes for a in user_data)
            total_quizzes = sum(a.quizzes_completed for a in user_data)
            
            # Get quiz scores for this user
            quiz_attempts = QuizAttempt.query.filter(
                QuizAttempt.user_id == user_id,
                QuizAttempt.completed_at >= datetime.combine(start_date, datetime.min.time()),
                QuizAttempt.completed_at <= datetime.combine(end_date, datetime.max.time())
            ).all()
            
            quiz_scores = [attempt.score / attempt.total_questions for attempt in quiz_attempts]
            avg_quiz_score = statistics.mean(quiz_scores) if quiz_scores else 0.0
            
            # Calculate learning velocity
            learning_velocities = [a.learning_velocity for a in user_data if a.learning_velocity > 0]
            avg_learning_velocity = statistics.mean(learning_velocities) if learning_velocities else 0.0
            
            peer_data.append({
                'study_time': total_study_time,
                'quiz_scores': avg_quiz_score,
                'learning_velocity': avg_learning_velocity,
                'completion_rate': total_quizzes / 30.0
            })
        
        return peer_data
    
    def _calculate_percentile(self, value: float, peer_values: List[float]) -> float:
        """Calculate percentile rank"""
        
        if not peer_values:
            return 50.0
        
        sorted_values = sorted(peer_values)
        rank = sum(1 for v in sorted_values if v <= value)
        percentile = (rank / len(sorted_values)) * 100
        
        return percentile
    
    def _get_performance_level(self, percentile: float) -> str:
        """Get performance level based on percentile"""
        
        if percentile >= 90:
            return "Excellent"
        elif percentile >= 75:
            return "Above Average"
        elif percentile >= 50:
            return "Average"
        elif percentile >= 25:
            return "Below Average"
        else:
            return "Needs Improvement"
    
    def _calculate_overall_performance(self, benchmarks: Dict[str, Any]) -> str:
        """Calculate overall performance level"""
        
        percentiles = [b['percentile'] for b in benchmarks.values()]
        if not percentiles:
            return "Unknown"
        
        avg_percentile = statistics.mean(percentiles)
        return self._get_performance_level(avg_percentile)
