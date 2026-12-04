"""
Rental Listing Content Generator
Crafts tailored, high-converting rental listings formatted for Facebook Marketplace,
Kijiji, Zumper/PadMapper, Rentals.ca, and Liv.rent.
Replicated authentically from owner's standard 315 Kent Street listing template.
"""

from typing import Dict, Any

DEFAULT_INTAKE_FORM_URL = "https://315kentstreet.ca/#apply"
BUILDING_EXTERIOR_FOLDER = "https://drive.google.com/drive/folders/1kll_JpcjeQ3KHYk8WtLOjuFmH2BI9CyO"
BUILDING_EXTERIOR_PHOTO = "Screenshot 2026-09-10 12.54.46 PM.png"
MASTER_DRIVE_FOLDER = "https://drive.google.com/drive/folders/1TAeTgXcOFydiAh6xYD7hBCZ0oAjXrqTt"
DEFAULT_PLAYLIST_URL = "https://www.youtube.com/playlist?list=PLLwTe84kfw7U"

def _get_media(unit: Dict[str, Any]) -> Dict[str, str]:
    cloud = unit.get("cloud_media", {})
    legacy = unit.get("media", {})
    return {
        "video_url": cloud.get("youtube_video_url") or legacy.get("video_walkthrough_url") or DEFAULT_PLAYLIST_URL,
        "drive_folder": cloud.get("google_drive_photos_folder") or legacy.get("photos_dir") or MASTER_DRIVE_FOLDER,
        "building_folder": cloud.get("building_exterior_folder") or BUILDING_EXTERIOR_FOLDER,
        "building_photo": cloud.get("building_exterior_photo") or BUILDING_EXTERIOR_PHOTO,
        "intake_form": unit.get("intake_form_url") or DEFAULT_INTAKE_FORM_URL,
        "playlist_url": DEFAULT_PLAYLIST_URL
    }

def get_unit_specific_bullet(unit: Dict[str, Any]) -> str:
    """Returns unit-specific floor/feature description bullet."""
    uid = unit.get("id", "")
    if uid == "unit_1":
        return "* Lower Level Unit 1 is half above ground and half below. Lots of light\n* The second bedroom is smaller so it would be suitable for an office, spare bedroom, small bedroom or den."
    elif uid == "unit_2":
        return "* Lower Level Unit 2 is half above ground and half below. Generous natural daylight and comfortable layout.\n* Video walkthrough of sister lower-level suite available to preview layout/finishes while Unit 2 video is filmed this Friday."
    elif uid == "unit_3":
        return "* Upper Level Unit 3 features a private walkout balcony overlooking the property grounds.\n* Full 2 bedroom layout with spacious living room."
    elif uid == "unit_4":
        return "* Unit 4 features clean modern laminate/hardwood style flooring in a quiet, peaceful building setting."
    elif uid == "unit_5":
        return "* Upper Level Unit 5 with expansive picture windows and elevated views.\n* Full kitchen with ample cabinet storage."
    elif uid == "unit_6":
        return "* Upper Level Unit 6 is a quiet corner suite offering maximum privacy and bright living spaces."
    else:
        return f"* {unit.get('notes', 'Well-maintained boutique apartment suite.')}"

def generate_standard_description(unit: Dict[str, Any], include_emojis: bool = False) -> str:
    """
    Standard description replicating the owner's Google Doc template.
    """
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)
    unit_bullet = get_unit_specific_bullet(unit)
    unit_label = unit.get("name", f"Unit {unit['id']}")
    avail_date = financials.get("available_date", "Immediately")

    rent_str = f"${financials['target_rent']:,}"
    form_link = media_info["intake_form"]
    video_link = media_info["video_url"]

    header_icon = "✨ " if include_emojis else ""
    point_prefix = "• " if include_emojis else "* "

    avail_intro = "immediately" if avail_date.lower() == "immediate" else f"for {avail_date}"

    video_section = f"🎥 YouTube Walkthrough Tour:\n{video_link}"
    if unit.get("id") == "unit_2":
        video_section = f"🎥 YouTube Walkthrough Tour (Model Suite / Similar Finishes):\n{video_link}\n*(Unit 2 specific walkthrough video being filmed this Friday!)*"

    desc = f"""Whitby Central, Renovated 2-Bed, Great Location, Most Utilities - {unit_label}

FILL OUT FORM TO SET SHOWING DATE/TIME:
{form_link}

Very clean and comfortable 2 bedroom (or 1 bed + den) available for rent {avail_intro}. Just a 5-minute walk to downtown Whitby, shopping, transit, grocery stores, 401, GO Transit, schools, and many other great amenities!

Includes one parking space with laundry on-site. The property has a beautiful yard and great neighbours. Located in a safe neighbourhood and in a small six unit apartment building.

{video_section}

KEY HIGHLIGHTS:
{point_prefix}Kent St off Brock, Whitby
{unit_bullet}
{point_prefix}Includes heat, on-site coin laundry, water and one parking space
{point_prefix}Renovated & very clean
{point_prefix}Five minute walk to everything including 401 and GO Train
{point_prefix}{rent_str} per month includes heat and water. Tenant pays hydro
{point_prefix}No Marijuana Growing / No Smoking of any kind in unit
{point_prefix}No Pets
{point_prefix}Suitable for Professional, retired or mature student
{point_prefix}Owners have many past references from previous tenants providing quality service
{point_prefix}Available {avail_date}

FILL OUT FORM TO SET SHOWING DATE/TIME:
{form_link}

We will contact qualified candidates for a showing. DO NOT EMAIL, USE THE FORM PLEASE."""
    return desc.strip()

def _fmt_num(val: Any) -> str:
    try:
        f = float(val)
        return str(int(f)) if f.is_integer() else str(f)
    except Exception:
        return str(val)

def generate_facebook_marketplace_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)

    beds = _fmt_num(specs['bedrooms'])
    baths = _fmt_num(specs['bathrooms'])
    price = _fmt_num(financials['target_rent'])
    title = f"{beds} Bed {baths} Bath - {unit['name']} | Whitby Central"
    if len(title) > 100:
        title = title[:97] + "..."

    description = generate_standard_description(unit, include_emojis=True)

    return {
        "platform": "Facebook Marketplace",
        "title": title,
        "price": price,
        "category": "Property Rentals",
        "rental_type": unit['type'],
        "bedrooms": beds,
        "bathrooms": baths,
        "sqft": _fmt_num(specs.get('sqft', 800)),
        "street_address": "315 Kent Street, Whitby, ON",
        "description": description,
        "video_link": media_info['video_url'],
        "drive_folder": media_info['drive_folder'],
        "intake_form": media_info['intake_form']
    }

def generate_kijiji_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)

    beds = _fmt_num(specs['bedrooms'])
    baths = _fmt_num(specs['bathrooms'])
    price = _fmt_num(financials['target_rent'])
    unit_label = unit.get("name", f"Unit {unit['id']}")
    title = f"{beds} Bed {baths} Bath - {unit_label} | Whitby Central"
    if len(title) > 70:
        title = f"Whitby Central {beds}-Bed Apt - Most Utilities ({unit['id']})"

    description = generate_standard_description(unit, include_emojis=False)

    return {
        "platform": "Kijiji Ontario",
        "title": title,
        "price": price,
        "category": "Apartments & Condos for Rent",
        "bedrooms": beds,
        "bathrooms": baths,
        "youtube_video_url": media_info['video_url'],
        "description": description,
        "drive_folder": media_info['drive_folder'],
        "intake_form": media_info['intake_form']
    }

def generate_zumper_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)

    unit_label = unit.get("name", f"Unit {unit['id']}")
    title = f"{address['street']} - 2 Bed / 1 Bath Boutique Suite | Whitby"

    # Zumper automated URL filter bypass
    base_desc = generate_standard_description(unit, include_emojis=False)
    zumper_safe_form = "315kentstreet . ca / #apply (copy into browser, remove spaces)"
    zumper_desc = base_desc.replace(media_info["intake_form"], zumper_safe_form)
    zumper_desc = zumper_desc.replace(
        "We will contact qualified candidates for a showing. DO NOT EMAIL, USE THE FORM PLEASE.",
        "We will contact qualified candidates for a showing. Please copy/paste the form link above or send a message here on Zumper to receive the direct link instantly."
    )

    auto_reply = (
        "Hi! Thank you for your interest in 315 Kent Street. "
        "To set up a private showing date & time, please fill out our quick pre-screening form here: "
        f"{media_info['intake_form']} - We will contact qualified candidates directly to schedule viewings."
    )

    return {
        "platform": "Zumper & PadMapper",
        "title": title,
        "price": _fmt_num(financials['target_rent']),
        "street_address": address['street'],
        "city": address['city'],
        "postal_code": address['postal_code'],
        "bedrooms": _fmt_num(specs['bedrooms']),
        "bathrooms": _fmt_num(specs['bathrooms']),
        "sqft": _fmt_num(specs['sqft']),
        "virtual_tour_url": media_info['video_url'],
        "virtual_tour_field_instruction": "Paste the virtual_tour_url into Zumper's dedicated Virtual Tour/Video field so Zumper creates the '1 Video / Tour 315 Kent Street' tab.",
        "description": zumper_desc,
        "drive_folder": media_info['drive_folder'],
        "building_exterior_folder": media_info['building_folder'],
        "building_exterior_photo": media_info['building_photo'],
        "intake_form": media_info['intake_form'],
        "auto_reply_message": auto_reply
    }

def generate_rentals_ca_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)

    unit_label = unit.get("name", f"Unit {unit['id']}")
    title = f"Whitby Central - Renovated 2-Bed Apartment ({unit_label})"

    description = generate_standard_description(unit, include_emojis=False)

    return {
        "platform": "Rentals.ca",
        "title": title,
        "price": _fmt_num(financials['target_rent']),
        "bedrooms": _fmt_num(specs['bedrooms']),
        "bathrooms": _fmt_num(specs['bathrooms']),
        "sqft": _fmt_num(specs['sqft']),
        "virtual_tour_url": media_info['video_url'],
        "description": description,
        "drive_folder": media_info['drive_folder'],
        "intake_form": media_info['intake_form']
    }

def generate_liv_rent_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    specs = unit["specs"]
    financials = unit["financials"]
    address = unit["address"]
    media_info = _get_media(unit)

    unit_label = unit.get("name", f"Unit {unit['id']}")
    title = f"Whitby Central 2-Bedroom Suite - {unit_label}"

    description = generate_standard_description(unit, include_emojis=False)

    return {
        "platform": "Liv.rent",
        "title": title,
        "price": str(financials['target_rent']),
        "bedrooms": str(specs['bedrooms']),
        "bathrooms": str(specs['bathrooms']),
        "sqft": str(specs['sqft']),
        "virtual_tour_url": media_info['video_url'],
        "description": description,
        "drive_folder": media_info['drive_folder'],
        "intake_form": media_info['intake_form']
    }

def generate_facebook_groups_listing(unit: Dict[str, Any]) -> Dict[str, str]:
    """Generates a 100% link-free post formatted for Facebook Housing Groups (avoids Admin Assist URL auto-denials)."""
    import re
    specs = unit["specs"]
    financials = unit["financials"]
    media_info = _get_media(unit)

    beds = _fmt_num(specs['bedrooms'])
    baths = _fmt_num(specs['bathrooms'])
    price = _fmt_num(financials['target_rent'])
    title = f"FOR RENT: {beds} Bed {baths} Bath — {unit['name']} | Whitby Central (${price}/mo)"

    raw_desc = generate_standard_description(unit, include_emojis=True)
    # Strip all URLs (http/https/forms.gle/youtube.com) and replace with DM-only CTAs
    clean_desc = re.sub(r'https?://\S+', '', raw_desc)
    clean_desc = clean_desc.replace(
        "FILL OUT FORM TO SET SHOWING DATE/TIME:",
        "📩 MESSAGE ME directly for the showing request form & video walkthrough tour!"
    )
    clean_desc = clean_desc.replace(
        "🎥 YouTube Walkthrough Tour (Model Suite / Similar Finishes):",
        "🎥 Video Walkthrough Tour available — message me and I will send it right over!"
    )
    clean_desc = clean_desc.replace(
        "🎥 YouTube Walkthrough Tour:",
        "🎥 Video Walkthrough Tour available — message me and I will send it right over!"
    )
    clean_desc = clean_desc.replace(
        "We will contact qualified candidates for a showing. DO NOT EMAIL, USE THE FORM PLEASE.",
        "Send me a message and I will reply with our quick showing request form right away!"
    )
    clean_desc = re.sub(r'\n{3,}', '\n\n', clean_desc).strip()

    dm_reply = (
        f"Hi! Thanks for your interest in {unit['name']} (315 Kent Street, Whitby). "
        f"You can watch the video walkthrough tour ({media_info['video_url']}) and request a private showing using our quick online form here: "
        f"{media_info['intake_form']} — We review submissions daily and will reach out to confirm a showing time!"
    )

    return {
        "platform": "Facebook Groups (Link-Free)",
        "title": title,
        "price": price,
        "bedrooms": beds,
        "bathrooms": baths,
        "sqft": _fmt_num(specs.get('sqft', 800)),
        "description": clean_desc,
        "auto_reply_message": dm_reply,
        "drive_folder": media_info['drive_folder'],
        "intake_form": media_info['intake_form']
    }

def package_all_listings_for_unit(unit: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "unit_id": unit["id"],
        "unit_name": unit["name"],
        "facebook_marketplace": generate_facebook_marketplace_listing(unit),
        "facebook_groups": generate_facebook_groups_listing(unit),
        "kijiji": generate_kijiji_listing(unit),
        "zumper": generate_zumper_listing(unit),
        "rentals_ca": generate_rentals_ca_listing(unit)
    }
