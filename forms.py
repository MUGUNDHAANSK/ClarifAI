from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SelectField, FileField, RadioField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError
from wtforms.widgets import TextArea
from models import User

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    password = PasswordField('Password', validators=[DataRequired()])

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(), 
        Length(min=3, max=80, message="Username must be between 3 and 80 characters")
    ])
    email = StringField('Email', validators=[DataRequired(), Email()])
    full_name = StringField('Full Name', validators=[
        DataRequired(),
        Length(min=2, max=100, message="Full name must be between 2 and 100 characters")
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=6, message="Password must be at least 6 characters long")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message="Passwords must match")
    ])
    terms = BooleanField('I agree to the Terms of Service and Privacy Policy', validators=[DataRequired(message="You must agree to the terms to create an account")])
    
    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('Username already exists. Please choose a different one.')
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already registered. Please use a different email.')

class ProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[
        DataRequired(),
        Length(min=2, max=100)
    ])
    bio = TextAreaField('Bio', validators=[Length(max=500)])
    
class QuestionForm(FlaskForm):
    subject = SelectField('Subject', coerce=int, validators=[DataRequired()])
    question = TextAreaField('Your Question', validators=[
        DataRequired(),
        Length(min=10, max=1000, message="Question must be between 10 and 1000 characters")
    ], render_kw={"rows": 4, "placeholder": "Ask your question here..."})

class FileUploadForm(FlaskForm):
    subject = SelectField('Subject', coerce=int, validators=[DataRequired()])
    file = FileField('Upload File', validators=[DataRequired()])
    description = TextAreaField('Description (Optional)', validators=[Length(max=500)])

class QuizAnswerForm(FlaskForm):
    def __init__(self, questions, *args, **kwargs):
        super(QuizAnswerForm, self).__init__(*args, **kwargs)
        for i, question in enumerate(questions):
            setattr(self, f'question_{question.id}', 
                   RadioField(f'Question {i+1}', 
                            choices=[('A', question.option_a), 
                                   ('B', question.option_b), 
                                   ('C', question.option_c), 
                                   ('D', question.option_d)],
                            validators=[DataRequired()]))

class PasswordResetRequestForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    
    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if not user:
            raise ValidationError('No account found with that email address.')

class PasswordResetForm(FlaskForm):
    password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=6, message="Password must be at least 6 characters long")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message="Passwords must match")
    ])
