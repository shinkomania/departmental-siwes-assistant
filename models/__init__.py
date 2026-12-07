"""
Models Package
--------------
Exports the shared database instance and all application data models.
"""
from .db import db
from .student import StudentProfile
from .organization import Organization
from .application import (
    SavedOrganization,
    PlacementApplication,
    ApplicationEvidence,
    ApplicationVerificationEvent,
)
from .guide import GuideTopic
from .academic import (
    Institution,
    AcademicUnit,
    Department,
    Programme,
    SIWESConfiguration,
)
from .user import User
from .access import Role, Permission, UserRoleAssignment, role_permissions
from .role_application import RoleApplication
from .directory_request import DirectoryRequest, DirectoryRequestMessage
from .notification import Notification
from .provenance import DataSource, SourceEvidence
from .academic_directory_identity import (
    AcademicDirectoryAlias,
    AcademicDirectorySourceIdentity,
)


__all__ = [
    'db',
    'User',
    'StudentProfile',
    'Organization',
    'SavedOrganization',
    'PlacementApplication',
    'ApplicationEvidence',
    'ApplicationVerificationEvent',
    'GuideTopic',
    'Institution',
    'AcademicUnit',
    'Department',
    'Programme',
    'SIWESConfiguration',
    'Role',
    'Permission',
    'UserRoleAssignment',
    'role_permissions',
    'RoleApplication',
    'DirectoryRequest',
    'DirectoryRequestMessage',
    'Notification',
    'DataSource',
    'SourceEvidence',
    'AcademicDirectoryAlias',
    'AcademicDirectorySourceIdentity',
]
