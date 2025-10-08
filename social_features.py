"""
Social Learning Features for CLARIFAI Educational Platform
Includes study groups, peer review, mentorship, and collaborative learning
"""

import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from models import db, User, Subject, StudyGroup, StudyGroupMember, Challenge, ChallengeParticipant, PeerReview, Mentorship, ContentCreation, ContentRating, ContentComment

class StudyGroupManager:
    """Manage study groups and collaborative learning"""
    
    def __init__(self):
        self.group_types = ['study', 'project', 'exam_prep', 'peer_learning']
        self.roles = ['member', 'moderator', 'admin']
    
    def create_study_group(self, creator_id: int, name: str, description: str, subject_id: int, 
                          is_private: bool = False, max_members: int = 10) -> StudyGroup:
        """Create a new study group"""
        
        group = StudyGroup(
            name=name,
            description=description,
            subject_id=subject_id,
            created_by=creator_id,
            is_private=is_private,
            max_members=max_members,
            current_members=1
        )
        
        db.session.add(group)
        db.session.commit()
        
        # Add creator as admin
        self.add_member(group.id, creator_id, 'admin')
        
        return group
    
    def add_member(self, group_id: int, user_id: int, role: str = 'member') -> bool:
        """Add a member to a study group"""
        
        group = StudyGroup.query.get(group_id)
        if not group:
            return False
        
        # Check if group is full
        if group.current_members >= group.max_members:
            return False
        
        # Check if user is already a member
        existing_member = StudyGroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
        if existing_member:
            return False
        
        member = StudyGroupMember(
            group_id=group_id,
            user_id=user_id,
            role=role
        )
        
        db.session.add(member)
        group.current_members += 1
        db.session.commit()
        
        return True
    
    def remove_member(self, group_id: int, user_id: int) -> bool:
        """Remove a member from a study group"""
        
        member = StudyGroupMember.query.filter_by(group_id=group_id, user_id=user_id).first()
        if not member:
            return False
        
        group = StudyGroup.query.get(group_id)
        if group:
            group.current_members -= 1
        
        db.session.delete(member)
        db.session.commit()
        
        return True
    
    def get_group_members(self, group_id: int) -> List[Dict]:
        """Get all members of a study group"""
        
        members = StudyGroupMember.query.filter_by(group_id=group_id).all()
        member_list = []
        
        for member in members:
            user = User.query.get(member.user_id)
            member_list.append({
                'id': member.id,
                'user_id': member.user_id,
                'username': user.username,
                'full_name': user.full_name,
                'role': member.role,
                'joined_at': member.joined_at,
                'contribution_points': member.contribution_points
            })
        
        return member_list
    
    def get_user_groups(self, user_id: int) -> List[Dict]:
        """Get all study groups a user belongs to"""
        
        memberships = StudyGroupMember.query.filter_by(user_id=user_id).all()
        groups = []
        
        for membership in memberships:
            group = StudyGroup.query.get(membership.group_id)
            subject = Subject.query.get(group.subject_id)
            
            groups.append({
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'subject': subject.name,
                'role': membership.role,
                'member_count': group.current_members,
                'max_members': group.max_members,
                'joined_at': membership.joined_at,
                'is_private': group.is_private
            })
        
        return groups
    
    def search_groups(self, subject_id: Optional[int] = None, is_private: bool = False, 
                     max_members: Optional[int] = None) -> List[Dict]:
        """Search for study groups"""
        
        query = StudyGroup.query.filter_by(is_private=is_private)
        
        if subject_id:
            query = query.filter_by(subject_id=subject_id)
        
        if max_members:
            query = query.filter(StudyGroup.max_members <= max_members)
        
        groups = query.all()
        group_list = []
        
        for group in groups:
            subject = Subject.query.get(group.subject_id)
            creator = User.query.get(group.created_by)
            
            group_list.append({
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'subject': subject.name,
                'creator': creator.username,
                'member_count': group.current_members,
                'max_members': group.max_members,
                'created_at': group.created_at,
                'is_private': group.is_private
            })
        
        return group_list

class ChallengeManager:
    """Manage challenges and tournaments"""
    
    def __init__(self):
        self.challenge_types = ['quiz', 'coding', 'speed_run', 'tournament', 'project']
        self.difficulty_levels = ['beginner', 'intermediate', 'advanced']
    
    def create_challenge(self, creator_id: int, title: str, description: str, subject_id: int,
                        challenge_type: str, difficulty_level: str, time_limit: Optional[int] = None,
                        max_participants: int = 50, points_reward: int = 100) -> Challenge:
        """Create a new challenge"""
        
        challenge = Challenge(
            title=title,
            description=description,
            subject_id=subject_id,
            created_by=creator_id,
            challenge_type=challenge_type,
            difficulty_level=difficulty_level,
            time_limit=time_limit,
            max_participants=max_participants,
            points_reward=points_reward,
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow() + timedelta(hours=24) if time_limit else None
        )
        
        db.session.add(challenge)
        db.session.commit()
        
        return challenge
    
    def join_challenge(self, challenge_id: int, user_id: int) -> bool:
        """Join a challenge"""
        
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return False
        
        # Check if challenge is still open
        if challenge.status != 'active' and challenge.status != 'draft':
            return False
        
        # Check if challenge is full
        if challenge.current_participants >= challenge.max_participants:
            return False
        
        # Check if user is already participating
        existing_participant = ChallengeParticipant.query.filter_by(
            challenge_id=challenge_id, user_id=user_id
        ).first()
        if existing_participant:
            return False
        
        participant = ChallengeParticipant(
            challenge_id=challenge_id,
            user_id=user_id,
            status='joined'
        )
        
        db.session.add(participant)
        challenge.current_participants += 1
        db.session.commit()
        
        return True
    
    def submit_challenge_result(self, challenge_id: int, user_id: int, score: int, 
                               time_taken: int) -> bool:
        """Submit challenge results"""
        
        participant = ChallengeParticipant.query.filter_by(
            challenge_id=challenge_id, user_id=user_id
        ).first()
        
        if not participant:
            return False
        
        participant.score = score
        participant.time_taken = time_taken
        participant.completed_at = datetime.utcnow()
        participant.status = 'completed'
        
        # Calculate points earned
        challenge = Challenge.query.get(challenge_id)
        participant.points_earned = challenge.points_reward if score > 70 else challenge.points_reward // 2
        
        db.session.commit()
        
        return True
    
    def get_challenge_leaderboard(self, challenge_id: int) -> List[Dict]:
        """Get challenge leaderboard"""
        
        participants = ChallengeParticipant.query.filter_by(
            challenge_id=challenge_id, status='completed'
        ).order_by(ChallengeParticipant.score.desc(), ChallengeParticipant.time_taken.asc()).all()
        
        leaderboard = []
        for i, participant in enumerate(participants):
            user = User.query.get(participant.user_id)
            leaderboard.append({
                'rank': i + 1,
                'user_id': participant.user_id,
                'username': user.username,
                'score': participant.score,
                'time_taken': participant.time_taken,
                'points_earned': participant.points_earned,
                'completed_at': participant.completed_at
            })
        
        return leaderboard
    
    def get_active_challenges(self, subject_id: Optional[int] = None) -> List[Dict]:
        """Get active challenges"""
        
        query = Challenge.query.filter_by(status='active')
        
        if subject_id:
            query = query.filter_by(subject_id=subject_id)
        
        challenges = query.all()
        challenge_list = []
        
        for challenge in challenges:
            subject = Subject.query.get(challenge.subject_id)
            creator = User.query.get(challenge.created_by)
            
            challenge_list.append({
                'id': challenge.id,
                'title': challenge.title,
                'description': challenge.description,
                'subject': subject.name,
                'creator': creator.username,
                'challenge_type': challenge.challenge_type,
                'difficulty_level': challenge.difficulty_level,
                'time_limit': challenge.time_limit,
                'participants': challenge.current_participants,
                'max_participants': challenge.max_participants,
                'points_reward': challenge.points_reward,
                'start_time': challenge.start_time,
                'end_time': challenge.end_time
            })
        
        return challenge_list

class PeerReviewManager:
    """Manage peer review system"""
    
    def __init__(self):
        self.content_types = ['project', 'essay', 'code', 'presentation', 'artwork']
    
    def submit_for_review(self, content_id: int, content_type: str, reviewee_id: int) -> bool:
        """Submit content for peer review"""
        
        # Find potential reviewers (users with similar skill levels)
        potential_reviewers = self._find_potential_reviewers(reviewee_id, content_type)
        
        if not potential_reviewers:
            return False
        
        # Assign reviewers (simple random assignment for now)
        assigned_reviewers = random.sample(potential_reviewers, min(3, len(potential_reviewers)))
        
        for reviewer_id in assigned_reviewers:
            review = PeerReview(
                reviewer_id=reviewer_id,
                reviewee_id=reviewee_id,
                content_type=content_type,
                content_id=content_id,
                is_anonymous=True
            )
            db.session.add(review)
        
        db.session.commit()
        return True
    
    def _find_potential_reviewers(self, reviewee_id: int, content_type: str) -> List[int]:
        """Find potential reviewers for content"""
        
        # Simple logic: find users with similar skill levels
        # In production, use more sophisticated matching algorithms
        
        from models import SkillMastery
        
        # Get reviewee's skill levels
        reviewee_skills = SkillMastery.query.filter_by(user_id=reviewee_id).all()
        
        potential_reviewers = []
        for skill in reviewee_skills:
            # Find users with similar skill levels (±0.2)
            similar_users = SkillMastery.query.filter(
                SkillMastery.subject_id == skill.subject_id,
                SkillMastery.user_id != reviewee_id,
                SkillMastery.mastery_level >= skill.mastery_level - 0.2,
                SkillMastery.mastery_level <= skill.mastery_level + 0.2
            ).all()
            
            for similar_skill in similar_users:
                if similar_skill.user_id not in potential_reviewers:
                    potential_reviewers.append(similar_skill.user_id)
        
        return potential_reviewers
    
    def submit_review(self, review_id: int, rating: int, feedback: str) -> bool:
        """Submit a peer review"""
        
        review = PeerReview.query.get(review_id)
        if not review:
            return False
        
        review.rating = rating
        review.feedback = feedback
        
        db.session.commit()
        return True
    
    def get_reviews_for_user(self, user_id: int) -> List[Dict]:
        """Get all reviews for a user's content"""
        
        reviews = PeerReview.query.filter_by(reviewee_id=user_id).all()
        review_list = []
        
        for review in reviews:
            reviewer = User.query.get(review.reviewer_id)
            review_list.append({
                'id': review.id,
                'content_type': review.content_type,
                'content_id': review.content_id,
                'rating': review.rating,
                'feedback': review.feedback,
                'reviewer': reviewer.username if not review.is_anonymous else 'Anonymous',
                'created_at': review.created_at
            })
        
        return review_list
    
    def get_reviews_by_user(self, user_id: int) -> List[Dict]:
        """Get all reviews given by a user"""
        
        reviews = PeerReview.query.filter_by(reviewer_id=user_id).all()
        review_list = []
        
        for review in reviews:
            reviewee = User.query.get(review.reviewee_id)
            review_list.append({
                'id': review.id,
                'content_type': review.content_type,
                'content_id': review.content_id,
                'rating': review.rating,
                'feedback': review.feedback,
                'reviewee': reviewee.username,
                'created_at': review.created_at
            })
        
        return review_list

class MentorshipManager:
    """Manage mentorship program"""
    
    def __init__(self):
        self.mentorship_statuses = ['active', 'completed', 'ended']
    
    def create_mentorship(self, mentor_id: int, mentee_id: int, subject_id: int, 
                         goals: List[str]) -> Mentorship:
        """Create a mentorship relationship"""
        
        mentorship = Mentorship(
            mentor_id=mentor_id,
            mentee_id=mentee_id,
            subject_id=subject_id,
            goals=goals,
            status='active'
        )
        
        db.session.add(mentorship)
        db.session.commit()
        
        return mentorship
    
    def find_mentors(self, mentee_id: int, subject_id: int) -> List[Dict]:
        """Find potential mentors for a mentee"""
        
        from models import SkillMastery
        
        # Get mentee's skill level
        mentee_skill = SkillMastery.query.filter_by(
            user_id=mentee_id, subject_id=subject_id
        ).first()
        
        if not mentee_skill:
            mentee_level = 0.0
        else:
            mentee_level = mentee_skill.mastery_level
        
        # Find users with higher skill levels in the same subject
        potential_mentors = SkillMastery.query.filter(
            SkillMastery.subject_id == subject_id,
            SkillMastery.user_id != mentee_id,
            SkillMastery.mastery_level > mentee_level + 0.3
        ).all()
        
        mentors = []
        for skill in potential_mentors:
            user = User.query.get(skill.user_id)
            
            # Check if user is already mentoring someone in this subject
            existing_mentorship = Mentorship.query.filter_by(
                mentor_id=skill.user_id, subject_id=subject_id, status='active'
            ).first()
            
            if not existing_mentorship:
                mentors.append({
                    'user_id': skill.user_id,
                    'username': user.username,
                    'full_name': user.full_name,
                    'skill_level': skill.mastery_level,
                    'bio': user.bio,
                    'level': user.level,
                    'total_points': user.total_points
                })
        
        return mentors
    
    def get_mentorship_requests(self, mentor_id: int) -> List[Dict]:
        """Get mentorship requests for a mentor"""
        
        # This would typically come from a separate requests table
        # For now, return empty list
        return []
    
    def get_mentorship_history(self, user_id: int) -> List[Dict]:
        """Get mentorship history for a user"""
        
        mentorships = Mentorship.query.filter(
            (Mentorship.mentor_id == user_id) | (Mentorship.mentee_id == user_id)
        ).all()
        
        history = []
        for mentorship in mentorships:
            subject = Subject.query.get(mentorship.subject_id)
            mentor = User.query.get(mentorship.mentor_id)
            mentee = User.query.get(mentorship.mentee_id)
            
            history.append({
                'id': mentorship.id,
                'subject': subject.name,
                'mentor': mentor.username,
                'mentee': mentee.username,
                'goals': mentorship.goals,
                'status': mentorship.status,
                'started_at': mentorship.started_at,
                'ended_at': mentorship.ended_at,
                'progress_notes': mentorship.progress_notes,
                'is_mentor': mentorship.mentor_id == user_id
            })
        
        return history
    
    def update_mentorship_progress(self, mentorship_id: int, progress_notes: str) -> bool:
        """Update mentorship progress"""
        
        mentorship = Mentorship.query.get(mentorship_id)
        if not mentorship:
            return False
        
        mentorship.progress_notes = progress_notes
        db.session.commit()
        
        return True

class ContentCreationManager:
    """Manage user-generated content"""
    
    def __init__(self):
        self.content_types = ['video', 'article', 'quiz', 'infographic', 'code', 'presentation']
        self.difficulty_levels = ['beginner', 'intermediate', 'advanced']
    
    def create_content(self, creator_id: int, title: str, description: str, 
                      content_type: str, content_url: str, subject_id: int,
                      difficulty_level: str, tags: List[str]) -> ContentCreation:
        """Create new educational content"""
        
        content = ContentCreation(
            creator_id=creator_id,
            title=title,
            description=description,
            content_type=content_type,
            content_url=content_url,
            subject_id=subject_id,
            difficulty_level=difficulty_level,
            tags=tags,
            is_public=True,
            is_verified=False
        )
        
        db.session.add(content)
        db.session.commit()
        
        return content
    
    def rate_content(self, content_id: int, user_id: int, rating: int, review: str = None) -> bool:
        """Rate and review content"""
        
        # Check if user already rated this content
        existing_rating = ContentRating.query.filter_by(
            content_id=content_id, user_id=user_id
        ).first()
        
        if existing_rating:
            existing_rating.rating = rating
            existing_rating.review = review
        else:
            rating_obj = ContentRating(
                content_id=content_id,
                user_id=user_id,
                rating=rating,
                review=review
            )
            db.session.add(rating_obj)
        
        # Update content's average rating
        self._update_content_rating(content_id)
        
        db.session.commit()
        return True
    
    def _update_content_rating(self, content_id: int):
        """Update content's average rating"""
        
        ratings = ContentRating.query.filter_by(content_id=content_id).all()
        if ratings:
            average_rating = sum(r.rating for r in ratings) / len(ratings)
            content = ContentCreation.query.get(content_id)
            content.rating_average = average_rating
    
    def comment_on_content(self, content_id: int, user_id: int, comment_text: str,
                          parent_comment_id: int = None) -> ContentComment:
        """Add a comment to content"""
        
        comment = ContentComment(
            content_id=content_id,
            user_id=user_id,
            comment_text=comment_text,
            parent_comment_id=parent_comment_id
        )
        
        db.session.add(comment)
        db.session.commit()
        
        return comment
    
    def get_content_by_subject(self, subject_id: int, content_type: str = None,
                              difficulty_level: str = None) -> List[Dict]:
        """Get content filtered by subject and other criteria"""
        
        query = ContentCreation.query.filter_by(subject_id=subject_id, is_public=True)
        
        if content_type:
            query = query.filter_by(content_type=content_type)
        
        if difficulty_level:
            query = query.filter_by(difficulty_level=difficulty_level)
        
        content_list = query.order_by(ContentCreation.created_at.desc()).all()
        
        results = []
        for content in content_list:
            creator = User.query.get(content.creator_id)
            subject = Subject.query.get(content.subject_id)
            
            results.append({
                'id': content.id,
                'title': content.title,
                'description': content.description,
                'content_type': content.content_type,
                'content_url': content.content_url,
                'subject': subject.name,
                'creator': creator.username,
                'difficulty_level': content.difficulty_level,
                'tags': content.tags,
                'views_count': content.views_count,
                'likes_count': content.likes_count,
                'rating_average': content.rating_average,
                'created_at': content.created_at,
                'is_verified': content.is_verified
            })
        
        return results
    
    def get_trending_content(self, limit: int = 10) -> List[Dict]:
        """Get trending content based on views and ratings"""
        
        content_list = ContentCreation.query.filter_by(is_public=True).order_by(
            ContentCreation.views_count.desc(), ContentCreation.rating_average.desc()
        ).limit(limit).all()
        
        results = []
        for content in content_list:
            creator = User.query.get(content.creator_id)
            subject = Subject.query.get(content.subject_id)
            
            results.append({
                'id': content.id,
                'title': content.title,
                'description': content.description,
                'content_type': content.content_type,
                'content_url': content.content_url,
                'subject': subject.name,
                'creator': creator.username,
                'difficulty_level': content.difficulty_level,
                'views_count': content.views_count,
                'likes_count': content.likes_count,
                'rating_average': content.rating_average,
                'created_at': content.created_at
            })
        
        return results
