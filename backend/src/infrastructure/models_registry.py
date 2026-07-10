"""Import every module's ORM models so they register on ``Base.metadata``.

Importing this module guarantees the full model graph is loaded, so SQLAlchemy
can resolve every foreign key (e.g. ``ai_usage_event.user_id -> users.id``).

The FastAPI app gets this for free because ``main.py`` imports all routers,
which transitively import their models. Standalone processes that do NOT go
through the app - notably the Celery worker/beat, which only autodiscover
``<module>.tasks`` - must import this so their metadata is complete, otherwise a
mapper whose FK target was never imported fails with ``NoReferencedTableError``.
"""

from __future__ import annotations

from src.modules.ai import models as _ai_models  # noqa: F401
from src.modules.analytics import models as _analytics_models  # noqa: F401
from src.modules.applications import models as _applications_models  # noqa: F401
from src.modules.auth import models as _auth_models  # noqa: F401
from src.modules.autopilot import models as _autopilot_models  # noqa: F401
from src.modules.chat import models as _chat_models  # noqa: F401
from src.modules.compliance import models as _compliance_models  # noqa: F401
from src.modules.credentials import models as _credentials_models  # noqa: F401
from src.modules.interview import models as _interview_models  # noqa: F401
from src.modules.monitoring import models as _monitoring_models  # noqa: F401
from src.modules.notifications import models as _notifications_models  # noqa: F401
from src.modules.resumes import models as _resumes_models  # noqa: F401
from src.modules.search import models as _search_models  # noqa: F401
from src.modules.sources import models as _sources_models  # noqa: F401
from src.modules.superadmin import models as _superadmin_models  # noqa: F401
