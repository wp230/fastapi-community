from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from app.auth.security import csrf_token
from app.database import ROOT
from app.services.posts import CATEGORIES

templates = Jinja2Templates(directory=ROOT / "templates")
templates.env.globals["categories"] = CATEGORIES


def screen(request, name, status=200, **context):
    context.update(user=getattr(request.state, "user", None), csrf=csrf_token(request))
    return templates.TemplateResponse(
        request=request, name=name + ".html", context=context, status_code=status
    )


def go(path):
    return RedirectResponse(path, status_code=303)
