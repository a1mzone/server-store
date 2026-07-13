from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from server_store.models import ConfigStatus, MachineStatus
from server_store.services import configs as configs_service
from server_store.services import inventory as inventory_service
from server_store.services import machines as machines_service
from server_store.services import orders as orders_service
from server_store.services.errors import ServiceError
from server_store.web.deps import get_db
from server_store.web.routers import configs, customers, inventory, invoices, machines, orders, parts
from server_store.web.templating import templates

WEB_DIR = Path(__file__).parent

app = FastAPI(title="Server Store")
app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "error.html", {"message": str(exc)}, status_code=400
    )


app.include_router(machines.router)
app.include_router(parts.router)
app.include_router(inventory.router)
app.include_router(configs.router)
app.include_router(customers.router)
app.include_router(orders.router)
app.include_router(invoices.router)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    session = next(get_db())
    try:
        counts = {
            "machines_in_stock": len(machines_service.list_machines(session, status=MachineStatus.IN_STOCK)),
            "configs_available": len(configs_service.list_configs(session, status=ConfigStatus.AVAILABLE)),
            "inventory_lots": len(inventory_service.list_inventory(session)),
            "orders": len(orders_service.list_orders(session)),
        }
    finally:
        session.close()

    return templates.TemplateResponse(request, "index.html", {"counts": counts})
