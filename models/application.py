"""
Placement Application and Bookmark Models
------------------------------------------
Allows students to track their SIWES application pipeline and save organizations.
"""
from datetime import datetime
from sqlalchemy import event
from .db import db

class SavedOrganization(db.Model):
    __tablename__ = 'saved_organizations'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student_profiles.id', ondelete='CASCADE'), nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'organization_id', name='uq_student_saved_org'),
    )

    def __repr__(self):
        return f"<SavedOrg Student:{self.student_id} Org:{self.organization_id}>"


class PlacementApplication(db.Model):
    __tablename__ = 'placement_applications'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student_profiles.id', ondelete='CASCADE'), nullable=False)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False)
    
    # Status options: Interested, Contacted, Application Submitted, Interview, Accepted, Rejected
    status = db.Column(db.String(50), nullable=False, default='Interested')
    notes = db.Column(db.Text, nullable=True) # e.g. "Submitted SIWES letter to HR, waiting for response."
    
    applied_date = db.Column(db.Date, nullable=True)
    declared_outcome = db.Column(db.String(50), nullable=True)
    verification_status = db.Column(
        db.String(50),
        nullable=False,
        default='Not Required',
    )
    verified_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=True,
    )
    verified_at = db.Column(db.DateTime, nullable=True)
    current_evidence_id = db.Column(
        db.Integer,
        db.ForeignKey(
            'application_evidence.id',
            name='fk_placement_applications_current_evidence',
            ondelete='SET NULL',
            use_alter=True,
        ),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    current_evidence = db.relationship(
        'ApplicationEvidence',
        foreign_keys=[current_evidence_id],
        post_update=True,
    )
    evidence_items = db.relationship(
        'ApplicationEvidence',
        foreign_keys='ApplicationEvidence.application_id',
        backref='application',
        cascade='all, delete-orphan',
        order_by='ApplicationEvidence.uploaded_at.desc()',
    )
    verification_events = db.relationship(
        'ApplicationVerificationEvent',
        backref='application',
        cascade='all, delete-orphan',
        order_by='ApplicationVerificationEvent.created_at.asc()',
    )

    __table_args__ = (
        db.UniqueConstraint('student_id', 'organization_id', name='uq_student_org_app'),
    )

    # Valid status list for validation
    STATUS_CHOICES = [
        'Interested',
        'Contacted',
        'Application Submitted',
        'Interview',
        'Accepted',
        'Rejected'
    ]

    VERIFICATION_STATUSES = [
        'Not Required',
        'Awaiting Verification',
        'Under Review',
        'Verified',
        'Returned for Clarification',
    ]

    def __repr__(self):
        return f"<Application Student:{self.student_id} Org:{self.organization_id} Status:{self.status}>"

    def to_dict(self):
        return {
            'id': self.id,
            'student_id': self.student_id,
            'organization_id': self.organization_id,
            'organization_name': self.organization.name if self.organization else 'Unknown',
            'status': self.status,
            'notes': self.notes,
            'applied_date': self.applied_date.strftime('%Y-%m-%d') if self.applied_date else None,
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M') if self.updated_at else None
        }


class ApplicationEvidence(db.Model):
    """Immutable uploaded evidence document for a placement application."""

    __tablename__ = 'application_evidence'

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey('placement_applications.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    document_type = db.Column(db.String(50), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    mime_type = db.Column(db.String(100), nullable=False)
    file_size_bytes = db.Column(db.Integer, nullable=False)
    sha256_checksum = db.Column(db.String(64), nullable=False)
    uploaded_by_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False,
    )
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class ApplicationVerificationEvent(db.Model):
    """Immutable append-only audit log for application verification."""

    __tablename__ = 'application_verification_events'

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(
        db.Integer,
        db.ForeignKey('placement_applications.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    evidence_id = db.Column(
        db.Integer,
        db.ForeignKey('application_evidence.id'),
        nullable=True,
    )
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey('users.id'),
        nullable=False,
    )
    action = db.Column(db.String(50), nullable=False)
    from_status = db.Column(db.String(50), nullable=True)
    to_status = db.Column(db.String(50), nullable=False)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


@event.listens_for(ApplicationVerificationEvent, 'before_update')
def _prevent_verification_event_update(mapper, connection, target):
    raise RuntimeError('ApplicationVerificationEvent is immutable.')


@event.listens_for(ApplicationVerificationEvent, 'before_delete')
def _prevent_verification_event_delete(mapper, connection, target):
    raise RuntimeError('ApplicationVerificationEvent is immutable.')
