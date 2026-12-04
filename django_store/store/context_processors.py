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
    profile_avatar_video_left = 0
    profile_avatar_video_top = 0
    profile_avatar_video_width = 100
    profile_avatar_video_height = 100
    if request.user.is_authenticated:
        profile = AccountProfile.objects.filter(user=request.user).only(
            "avatar",
            "avatar_video_left",
            "avatar_video_top",
            "avatar_video_width",
            "avatar_video_height",
        ).first()
        if profile and profile.avatar:
            profile_avatar = profile.avatar.url
            profile_avatar_is_video = profile.avatar.name.lower().endswith((".mp4", ".webm"))
            profile_avatar_video_left = profile.avatar_video_left
            profile_avatar_video_top = profile.avatar_video_top
            profile_avatar_video_width = profile.avatar_video_width
            profile_avatar_video_height = profile.avatar_video_height
    return {
        "cart_count": sum(int(item["quantity"]) for item in items.values()),
        "cart_total": total,
        "profile_avatar": profile_avatar,
        "profile_avatar_is_video": profile_avatar_is_video,
        "profile_avatar_video_left": profile_avatar_video_left,
        "profile_avatar_video_top": profile_avatar_video_top,
        "profile_avatar_video_width": profile_avatar_video_width,
        "profile_avatar_video_height": profile_avatar_video_height,
    }
