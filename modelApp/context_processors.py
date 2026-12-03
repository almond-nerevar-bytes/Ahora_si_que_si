def carrito_context(request):
    """Expone el contador del carrito de sesión en todas las plantillas."""
    carrito = request.session.get('carrito', {})
    if not isinstance(carrito, dict):
        return {'carrito_total_items': 0}
    total = 0
    for cantidad in carrito.values():
        try:
            total += max(int(cantidad), 0)
        except (TypeError, ValueError):
            continue
    return {'carrito_total_items': total}
