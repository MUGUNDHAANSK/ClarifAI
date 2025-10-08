from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Profile information
    full_name = db.Column(db.String(100))
    bio = db.Column(db.Text)
    avatar_url = db.Column(db.String(255))
    
    # Gamification
    total_points = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    current_streak = db.Column(db.Integer, default=0)
    longest_streak = db.Column(db.Integer, default=0)
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def add_points(self, points):
        self.total_points += points
        # Level up logic (every 1000 points = 1 level)
        new_level = (self.total_points // 1000) + 1
        if new_level > self.level:
            self.level = new_level
        db.session.commit()
    
    def update_streak(self):
        now = datetime.utcnow()
        if self.last_activity:
            days_diff = (now.date() - self.last_activity.date()).days
            if days_diff == 1:
                self.current_streak += 1
            elif days_diff > 1:
                self.current_streak = 1
        else:
            self.current_streak = 1
        
        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak
        
        self.last_activity = now
        db.session.commit()
    
    def get_earned_badges(self):
        return [ua.achievement for ua in self.achievements]

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    icon = db.Column(db.String(50))
    color = db.Column(db.String(20))
    
    # Relationships
    questions = db.relationship('Question', backref='subject', lazy=True)
    quizzes = db.relationship('Quiz', backref='subject', lazy=True)
    files = db.relationship('UploadedFile', backref='subject', lazy=True)

class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    question_text = db.Column(db.Text, nullable=False)
    answer_text = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    points_awarded = db.Column(db.Integer, default=10)

class Quiz(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    questions = db.relationship('QuizQuestion', backref='quiz', lazy=True)
    attempts = db.relationship('QuizAttempt', backref='quiz', lazy=True)

class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(500))
    option_b = db.Column(db.String(500))
    option_c = db.Column(db.String(500))
    option_d = db.Column(db.String(500))
    correct_answer = db.Column(db.String(1), nullable=False)  # A, B, C, or D
    explanation = db.Column(db.Text)

class QuizAttempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quiz.id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total_questions = db.Column(db.Integer, nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    time_taken = db.Column(db.Integer)  # in seconds
    points_earned = db.Column(db.Integer, default=0)

class Achievement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    icon = db.Column(db.String(50))
    condition_type = db.Column(db.String(50))  # points, streak, questions, quizzes, etc.
    condition_value = db.Column(db.Integer)
    points_reward = db.Column(db.Integer, default=50)
    
    # Relationships
    user_achievements = db.relationship('UserAchievement', backref='achievement', lazy=True)

class UserAchievement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey('achievement.id'), nullable=False)
    earned_at = db.Column(db.DateTime, default=datetime.utcnow)
    progress = db.Column(db.Float, default=0.0)  # For partial achievements
    context_data = db.Column(db.JSON)  # Store contextual information about how achievement was earned
    
    __table_args__ = (db.UniqueConstraint('user_id', 'achievement_id'),)

# Advanced Gamification Models
class SkillMastery(db.Model):
    """Tracks user mastery levels for different skills/subjects"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    skill_name = db.Column(db.String(100), nullable=False)  # e.g., 'algebra', 'python_basics'
    mastery_level = db.Column(db.Float, default=0.0)  # 0.0 to 1.0
    total_practice_time = db.Column(db.Integer, default=0)  # in minutes
    correct_answers = db.Column(db.Integer, default=0)
    total_attempts = db.Column(db.Integer, default=0)
    last_practiced = db.Column(db.DateTime, default=datetime.utcnow)
    streak_days = db.Column(db.Integer, default=0)

class StudyGroup(db.Model):
    """Study groups for collaborative learning"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_private = db.Column(db.Boolean, default=False)
    max_members = db.Column(db.Integer, default=10)
    current_members = db.Column(db.Integer, default=1)
    
    # Relationships
    members = db.relationship('StudyGroupMember', backref='group', lazy=True)
    challenges = db.relationship('Challenge', backref='group', lazy=True)

class StudyGroupMember(db.Model):
    """Members of study groups"""
    id = db.Column(db.Integer, primary_key=True)
    group_id = db.Column(db.Integer, db.ForeignKey('study_group.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    role = db.Column(db.String(20), default='member')  # 'member', 'moderator', 'admin'
    contribution_points = db.Column(db.Integer, default=0)
    
    __table_args__ = (db.UniqueConstraint('group_id', 'user_id'),)

class Challenge(db.Model):
    """Timed challenges and tournaments"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    group_id = db.Column(db.Integer, db.ForeignKey('study_group.id'))
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    challenge_type = db.Column(db.String(50))  # 'quiz', 'coding', 'speed_run', 'tournament'
    difficulty_level = db.Column(db.String(20), default='intermediate')
    time_limit = db.Column(db.Integer)  # in minutes, None for no limit
    max_participants = db.Column(db.Integer, default=50)
    current_participants = db.Column(db.Integer, default=0)
    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='draft')  # 'draft', 'active', 'completed', 'cancelled'
    points_reward = db.Column(db.Integer, default=100)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    participants = db.relationship('ChallengeParticipant', backref='challenge', lazy=True)

class ChallengeParticipant(db.Model):
    """Participants in challenges"""
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenge.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    score = db.Column(db.Integer, default=0)
    time_taken = db.Column(db.Integer)  # in seconds
    rank = db.Column(db.Integer)
    points_earned = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='joined')  # 'joined', 'in_progress', 'completed', 'disqualified'
    
    __table_args__ = (db.UniqueConstraint('challenge_id', 'user_id'),)

class LearningAnalytics(db.Model):
    """Detailed learning analytics for users"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    date = db.Column(db.Date, nullable=False)
    study_time_minutes = db.Column(db.Integer, default=0)
    questions_asked = db.Column(db.Integer, default=0)
    quizzes_completed = db.Column(db.Integer, default=0)
    videos_watched = db.Column(db.Integer, default=0)
    files_uploaded = db.Column(db.Integer, default=0)
    points_earned = db.Column(db.Integer, default=0)
    average_quiz_score = db.Column(db.Float)
    topics_covered = db.Column(db.JSON)  # List of topics studied
    weak_areas = db.Column(db.JSON)  # Identified weak areas
    learning_velocity = db.Column(db.Float)  # Points per minute
    retention_rate = db.Column(db.Float)  # Knowledge retention metric
    
    __table_args__ = (db.UniqueConstraint('user_id', 'date'),)

class Leaderboard(db.Model):
    """Global and group leaderboards"""
    id = db.Column(db.Integer, primary_key=True)
    leaderboard_type = db.Column(db.String(50))  # 'global', 'subject', 'group', 'challenge'
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    group_id = db.Column(db.Integer, db.ForeignKey('study_group.id'))
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenge.id'))
    period = db.Column(db.String(20))  # 'daily', 'weekly', 'monthly', 'all_time'
    metric = db.Column(db.String(50))  # 'points', 'streak', 'quizzes', 'challenges'
    updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    entries = db.relationship('LeaderboardEntry', backref='leaderboard', lazy=True)

class LeaderboardEntry(db.Model):
    """Individual leaderboard entries"""
    id = db.Column(db.Integer, primary_key=True)
    leaderboard_id = db.Column(db.Integer, db.ForeignKey('leaderboard.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rank = db.Column(db.Integer, nullable=False)
    score = db.Column(db.Float, nullable=False)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('leaderboard_id', 'user_id'),)

class UploadedFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    session_id = db.Column(db.Integer, db.ForeignKey('chat_session.id'))
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(50))
    extracted_content = db.Column(db.Text)
    extracted_text = db.Column(db.Text)  # For text extraction from files
    analysis_data = db.Column(db.JSON)  # Store AI analysis of the file
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed = db.Column(db.Boolean, default=False)
    
    session = db.relationship('ChatSession', backref='uploaded_files')

class ChatHistory(db.Model):
    __tablename__ = 'chat_history'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    session_id = db.Column(db.String(50), nullable=False)  # UUID or unique session identifier
    message_type = db.Column(db.String(10), nullable=False)  # 'user' or 'bot'
    message_content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref='chat_history_entries')
    
    __table_args__ = (db.Index('idx_user_session_timestamp', 'user_id', 'session_id', 'timestamp'),)

# Advanced Features Models
class LearningPath(db.Model):
    """Adaptive learning paths for personalized education"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    difficulty_level = db.Column(db.String(20), default='beginner')  # beginner, intermediate, advanced
    estimated_duration = db.Column(db.Integer)  # in hours
    prerequisites = db.Column(db.JSON)  # List of required skills/topics
    learning_objectives = db.Column(db.JSON)  # List of learning goals
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_ai_generated = db.Column(db.Boolean, default=False)
    
    # Relationships
    modules = db.relationship('LearningModule', backref='path', lazy=True)
    enrollments = db.relationship('PathEnrollment', backref='path', lazy=True)

class LearningModule(db.Model):
    """Individual modules within learning paths"""
    id = db.Column(db.Integer, primary_key=True)
    path_id = db.Column(db.Integer, db.ForeignKey('learning_path.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    module_type = db.Column(db.String(50))  # 'video', 'quiz', 'reading', 'practice', 'project'
    content_url = db.Column(db.String(500))
    duration_minutes = db.Column(db.Integer)
    order_index = db.Column(db.Integer, default=0)
    is_required = db.Column(db.Boolean, default=True)
    unlock_conditions = db.Column(db.JSON)  # Conditions to unlock this module
    
    # Relationships
    completions = db.relationship('ModuleCompletion', backref='module', lazy=True)

class PathEnrollment(db.Model):
    """User enrollments in learning paths"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    path_id = db.Column(db.Integer, db.ForeignKey('learning_path.id'), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    progress_percentage = db.Column(db.Float, default=0.0)
    current_module_id = db.Column(db.Integer, db.ForeignKey('learning_module.id'))
    status = db.Column(db.String(20), default='active')  # active, paused, completed, dropped
    
    __table_args__ = (db.UniqueConstraint('user_id', 'path_id'),)

class ModuleCompletion(db.Model):
    """Track completion of individual modules"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey('learning_module.id'), nullable=False)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    time_spent_minutes = db.Column(db.Integer, default=0)
    score = db.Column(db.Float)  # For scored modules
    points_earned = db.Column(db.Integer, default=0)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'module_id'),)

class LiveSession(db.Model):
    """Live learning sessions and webinars"""
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    scheduled_time = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, default=60)
    max_participants = db.Column(db.Integer, default=50)
    current_participants = db.Column(db.Integer, default=0)
    meeting_url = db.Column(db.String(500))
    recording_url = db.Column(db.String(500))
    status = db.Column(db.String(20), default='scheduled')  # scheduled, live, completed, cancelled
    is_interactive = db.Column(db.Boolean, default=True)
    requires_registration = db.Column(db.Boolean, default=True)
    
    # Relationships
    participants = db.relationship('SessionParticipant', backref='session', lazy=True)

class SessionParticipant(db.Model):
    """Participants in live sessions"""
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('live_session.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    joined_at = db.Column(db.DateTime)
    left_at = db.Column(db.DateTime)
    attendance_duration = db.Column(db.Integer, default=0)  # in minutes
    participation_score = db.Column(db.Float, default=0.0)
    
    __table_args__ = (db.UniqueConstraint('session_id', 'user_id'),)

class PeerReview(db.Model):
    """Peer review system for collaborative learning"""
    id = db.Column(db.Integer, primary_key=True)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    reviewee_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    content_type = db.Column(db.String(50))  # 'project', 'essay', 'code', 'presentation'
    content_id = db.Column(db.Integer)  # ID of the content being reviewed
    rating = db.Column(db.Integer)  # 1-5 stars
    feedback = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_anonymous = db.Column(db.Boolean, default=False)
    
    # Relationships
    reviewer = db.relationship('User', foreign_keys=[reviewer_id], backref='reviews_given')
    reviewee = db.relationship('User', foreign_keys=[reviewee_id], backref='reviews_received')

class Mentorship(db.Model):
    """Mentorship program between advanced and beginner students"""
    id = db.Column(db.Integer, primary_key=True)
    mentor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    mentee_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    started_at = db.Column(db.DateTime, default=datetime.utcnow)
    ended_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='active')  # active, completed, ended
    goals = db.Column(db.JSON)  # Learning goals for the mentorship
    progress_notes = db.Column(db.Text)
    
    # Relationships
    mentor = db.relationship('User', foreign_keys=[mentor_id], backref='mentoring_relationships')
    mentee = db.relationship('User', foreign_keys=[mentee_id], backref='mentorship_relationships')
    
    __table_args__ = (db.UniqueConstraint('mentor_id', 'mentee_id', 'subject_id'),)

class CareerPath(db.Model):
    """Career guidance and path planning"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    industry = db.Column(db.String(100))
    required_skills = db.Column(db.JSON)  # List of required skills
    salary_range = db.Column(db.String(50))  # e.g., "$50k-$80k"
    growth_projection = db.Column(db.String(50))  # e.g., "15% growth"
    education_requirements = db.Column(db.JSON)
    related_subjects = db.Column(db.JSON)  # List of related subject IDs
    
    # Relationships
    user_interests = db.relationship('UserCareerInterest', backref='career_path', lazy=True)

class UserCareerInterest(db.Model):
    """User interests in specific career paths"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    career_path_id = db.Column(db.Integer, db.ForeignKey('career_path.id'), nullable=False)
    interest_level = db.Column(db.Integer, default=1)  # 1-5 scale
    target_timeline = db.Column(db.String(50))  # e.g., "1-2 years", "3-5 years"
    current_skill_level = db.Column(db.Float, default=0.0)  # 0.0 to 1.0
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'career_path_id'),)

class ContentCreation(db.Model):
    """User-generated educational content"""
    id = db.Column(db.Integer, primary_key=True)
    creator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    content_type = db.Column(db.String(50))  # 'video', 'article', 'quiz', 'infographic', 'code'
    content_url = db.Column(db.String(500))
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    difficulty_level = db.Column(db.String(20), default='beginner')
    tags = db.Column(db.JSON)  # List of tags
    is_public = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    views_count = db.Column(db.Integer, default=0)
    likes_count = db.Column(db.Integer, default=0)
    rating_average = db.Column(db.Float, default=0.0)
    
    # Relationships
    ratings = db.relationship('ContentRating', backref='content', lazy=True)
    comments = db.relationship('ContentComment', backref='content', lazy=True)

class ContentRating(db.Model):
    """Ratings for user-generated content"""
    id = db.Column(db.Integer, primary_key=True)
    content_id = db.Column(db.Integer, db.ForeignKey('content_creation.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    review = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (db.UniqueConstraint('content_id', 'user_id'),)

class ContentComment(db.Model):
    """Comments on user-generated content"""
    id = db.Column(db.Integer, primary_key=True)
    content_id = db.Column(db.Integer, db.ForeignKey('content_creation.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    comment_text = db.Column(db.Text, nullable=False)
    parent_comment_id = db.Column(db.Integer, db.ForeignKey('content_comment.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_edited = db.Column(db.Boolean, default=False)
    
    # Relationships
    parent_comment = db.relationship('ContentComment', remote_side=[id], backref='replies')

class Notification(db.Model):
    """User notifications system"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50))  # 'achievement', 'challenge', 'mentorship', 'study_group'
    related_id = db.Column(db.Integer)  # ID of related object
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    action_url = db.Column(db.String(500))  # URL to navigate to when clicked

class AIInsight(db.Model):
    """AI-generated insights and recommendations"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    insight_type = db.Column(db.String(50))  # 'learning_pattern', 'weakness', 'strength', 'recommendation'
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    confidence_score = db.Column(db.Float, default=0.0)  # 0.0 to 1.0
    data_points = db.Column(db.JSON)  # Supporting data for the insight
    action_suggestions = db.Column(db.JSON)  # Suggested actions
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_viewed = db.Column(db.Boolean, default=False)

def init_default_data():
    """Initialize default subjects, achievements, and advanced features"""
    
    # Default subjects
    subjects = [
        {'name': 'Mathematics', 'slug': 'mathematics', 'icon': 'fas fa-calculator', 'color': 'primary', 'description': 'Algebra, Calculus, Geometry, Statistics'},
        {'name': 'Physics', 'slug': 'physics', 'icon': 'fas fa-atom', 'color': 'success', 'description': 'Mechanics, Thermodynamics, Electromagnetism'},
        {'name': 'Chemistry', 'slug': 'chemistry', 'icon': 'fas fa-flask', 'color': 'info', 'description': 'Organic, Inorganic, Physical Chemistry'},
        {'name': 'Computer Science', 'slug': 'computer-science', 'icon': 'fas fa-laptop-code', 'color': 'warning', 'description': 'Programming, Algorithms, Data Structures'},
        {'name': 'Biology', 'slug': 'biology', 'icon': 'fas fa-dna', 'color': 'success', 'description': 'Cell Biology, Genetics, Ecology'},
        {'name': 'English', 'slug': 'english', 'icon': 'fas fa-book', 'color': 'danger', 'description': 'Literature, Grammar, Writing'},
        {'name': 'History', 'slug': 'history', 'icon': 'fas fa-landmark', 'color': 'secondary', 'description': 'World History, Ancient Civilizations'},
        {'name': 'Geography', 'slug': 'geography', 'icon': 'fas fa-globe', 'color': 'info', 'description': 'Physical Geography, Human Geography'}
    ]
    
    for subject_data in subjects:
        if not Subject.query.filter_by(slug=subject_data['slug']).first():
            subject = Subject(**subject_data)
            db.session.add(subject)
    
    # Default achievements
    achievements = [
        {'name': 'First Question', 'description': 'Asked your first question', 'icon': '🎯', 'condition_type': 'questions', 'condition_value': 1, 'points_reward': 25},
        {'name': 'Curious Learner', 'description': 'Asked 10 questions', 'icon': '🤔', 'condition_type': 'questions', 'condition_value': 10, 'points_reward': 100},
        {'name': 'Knowledge Seeker', 'description': 'Asked 50 questions', 'icon': '🔍', 'condition_type': 'questions', 'condition_value': 50, 'points_reward': 250},
        {'name': 'Study Buddy', 'description': 'Uploaded your first study material', 'icon': '📚', 'condition_type': 'uploads', 'condition_value': 1, 'points_reward': 50},
        {'name': 'Resource Collector', 'description': 'Uploaded 10 study materials', 'icon': '📁', 'condition_type': 'uploads', 'condition_value': 10, 'points_reward': 200},
        {'name': 'Streak Master', 'description': 'Maintained a 7-day learning streak', 'icon': '🔥', 'condition_type': 'streak', 'condition_value': 7, 'points_reward': 300},
        {'name': 'Dedicated Student', 'description': 'Maintained a 30-day learning streak', 'icon': '⭐', 'condition_type': 'streak', 'condition_value': 30, 'points_reward': 1000},
        {'name': 'Quiz Master', 'description': 'Completed 5 quizzes with 80%+ score', 'icon': '🏆', 'condition_type': 'quiz_score', 'condition_value': 5, 'points_reward': 400},
        {'name': 'Point Collector', 'description': 'Earned 1000 points', 'icon': '💎', 'condition_type': 'points', 'condition_value': 1000, 'points_reward': 100},
        {'name': 'Level Up', 'description': 'Reached Level 5', 'icon': '🚀', 'condition_type': 'level', 'condition_value': 5, 'points_reward': 500},
        # Advanced achievements
        {'name': 'Social Learner', 'description': 'Joined your first study group', 'icon': '👥', 'condition_type': 'study_group', 'condition_value': 1, 'points_reward': 150},
        {'name': 'Mentor', 'description': 'Became a mentor to another student', 'icon': '🎓', 'condition_type': 'mentorship', 'condition_value': 1, 'points_reward': 500},
        {'name': 'Content Creator', 'description': 'Created your first educational content', 'icon': '✍️', 'condition_type': 'content_creation', 'condition_value': 1, 'points_reward': 200},
        {'name': 'Challenge Champion', 'description': 'Won your first challenge', 'icon': '🥇', 'condition_type': 'challenge_win', 'condition_value': 1, 'points_reward': 300},
        {'name': 'Live Learner', 'description': 'Attended your first live session', 'icon': '📺', 'condition_type': 'live_session', 'condition_value': 1, 'points_reward': 100}
    ]
    
    for achievement_data in achievements:
        if not Achievement.query.filter_by(name=achievement_data['name']).first():
            achievement = Achievement(**achievement_data)
            db.session.add(achievement)
    
    # Default career paths
    career_paths = [
        {
            'name': 'Software Developer',
            'description': 'Build applications and software solutions',
            'industry': 'Technology',
            'required_skills': ['Programming', 'Problem Solving', 'Algorithms', 'Data Structures'],
            'salary_range': '$60k-$120k',
            'growth_projection': '22% growth',
            'education_requirements': ['Computer Science Degree', 'Bootcamp', 'Self-taught'],
            'related_subjects': [4]  # Computer Science
        },
        {
            'name': 'Data Scientist',
            'description': 'Analyze data to extract insights and build predictive models',
            'industry': 'Technology',
            'required_skills': ['Statistics', 'Machine Learning', 'Python', 'SQL'],
            'salary_range': '$80k-$150k',
            'growth_projection': '35% growth',
            'education_requirements': ['Statistics/Mathematics Degree', 'Data Science Bootcamp'],
            'related_subjects': [1, 4]  # Mathematics, Computer Science
        },
        {
            'name': 'Research Scientist',
            'description': 'Conduct scientific research and experiments',
            'industry': 'Research',
            'required_skills': ['Research Methods', 'Data Analysis', 'Critical Thinking'],
            'salary_range': '$50k-$100k',
            'growth_projection': '8% growth',
            'education_requirements': ['PhD in relevant field'],
            'related_subjects': [2, 3, 5]  # Physics, Chemistry, Biology
        },
        {
            'name': 'Teacher/Educator',
            'description': 'Educate and inspire the next generation',
            'industry': 'Education',
            'required_skills': ['Communication', 'Patience', 'Subject Knowledge'],
            'salary_range': '$40k-$80k',
            'growth_projection': '4% growth',
            'education_requirements': ['Teaching Degree', 'Subject Matter Expertise'],
            'related_subjects': [1, 2, 3, 4, 5, 6, 7, 8]  # All subjects
        }
    ]
    
    for career_data in career_paths:
        if not CareerPath.query.filter_by(name=career_data['name']).first():
            career_path = CareerPath(**career_data)
            db.session.add(career_path)
    
    db.session.commit()

# Chat and File Processing Models
class ChatSession(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'))
    context_data = db.Column(db.JSON)  # Store conversation context
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = db.relationship('User', backref='chat_sessions')
    subject = db.relationship('Subject', backref='chat_sessions')
    messages = db.relationship('ChatMessage', backref='session', lazy='dynamic', cascade='all, delete-orphan')

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('chat_session.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message_type = db.Column(db.String(20), nullable=False)  # 'user', 'assistant', 'system'
    content = db.Column(db.Text, nullable=False)
    message_data = db.Column(db.JSON)  # Store additional data like file info, video links, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='chat_messages')

