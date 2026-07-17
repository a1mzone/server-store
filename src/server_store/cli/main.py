import typer

from server_store.cli import config, customer, db, inventory, invoice, machine, order, part

app = typer.Typer(help="Manage refurbished server inventory, configs, and sales.", no_args_is_help=True)

app.add_typer(machine.app, name="machine")
app.add_typer(part.app, name="part")
app.add_typer(inventory.app, name="inventory")
app.add_typer(config.app, name="config")
app.add_typer(customer.app, name="customer")
app.add_typer(order.app, name="order")
app.add_typer(invoice.app, name="invoice")
app.add_typer(db.app, name="db")


if __name__ == "__main__":
    app()
