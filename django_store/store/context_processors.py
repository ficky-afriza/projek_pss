from decimal import Decimal

from .models import AccountProfile


def cart(request):
    items = request.session.get("cart", {})
    total = sum(
        (Decimal(str(item["price"])) - Decimal(str(item.get("discount", "0"))))
        * int(item["quantity"])
        for item in items.values()
    )
    profile_avatar = ""
    profile_avatar_is_video = False
    if request.user.is_authenticated:
        profile = AccountProfile.objects.filter(user=request.user).only("avatar").first()
        if profile and profile.avatar:
            profile_avatar = profile.avatar.url
            profile_avatar_is_video = profile.avatar.name.lower().endswith((".mp4", ".webm"))
    return {
        "cart_count": sum(int(item["quantity"]) for item in items.values()),
        "cart_total": total,
        "profile_avatar": profile_avatar,
        "profile_avatar_is_video": profile_avatar_is_video,
    }
