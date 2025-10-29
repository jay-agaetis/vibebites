"""
Color palette configuration for VibeBites
Pastel Coffee Theme - Inspired by coffee, cream, and cozy cafe vibes ☕
"""

# Main coffee color palette
COLORS = {
    'cream': '#F5E6D3',        # Warm cream, like milk in coffee
    'latte': '#D4A574',        # Creamy latte, caramel notes
    'espresso': '#6B4423',     # Rich espresso brown
    'cappuccino': '#E8D5C4',   # Frothy cappuccino foam
    'mocha': '#8B6F47'         # Chocolatey mocha
}

# Extended color shades (Tailwind-style 100-900)

CREAM_SHADES = {
    100: '#FFFFFF',  # Pure white
    200: '#FFF8F0',  # Lightest cream
    300: '#F5E6D3',  # Base - Warm cream
    400: '#EDD9C0',  # Deeper cream
    500: '#E5CCAD',  # Rich cream
    600: '#DDB896',  # Caramel cream
    700: '#C9A682',  # Toasted cream
    800: '#B5946E',  # Deep cream
    900: '#9A7E5C'   # Darkest cream
}

LATTE_SHADES = {
    100: '#F9EFE6',  # Lightest latte
    200: '#F0DECA',  # Light latte
    300: '#E7CDAE',  # Soft latte
    400: '#DEBB92',  # Medium latte
    500: '#D4A574',  # Base - Perfect latte
    600: '#C89662',  # Strong latte
    700: '#B8824D',  # Bold latte
    800: '#A0703F',  # Dark latte
    900: '#8A5E33'   # Darkest latte
}

ESPRESSO_SHADES = {
    100: '#E5D4C1',  # Lightest roast
    200: '#C4A687',  # Light roast
    300: '#A3885D',  # Medium roast
    400: '#876B42',  # Medium-dark roast
    500: '#6B4423',  # Base - Dark roast espresso
    600: '#5A391D',  # Extra dark
    700: '#4A2F18',  # French roast
    800: '#3A2513',  # Italian roast
    900: '#2A1B0E'   # Darkest roast
}

CAPPUCCINO_SHADES = {
    100: '#FEFDFB',  # Lightest foam
    200: '#F5F0EA',  # Light foam
    300: '#E8D5C4',  # Base - Cappuccino foam
    400: '#DFC5B0',  # Warm foam
    500: '#D6B59C',  # Rich foam
    600: '#C9A488',  # Caramel foam
    700: '#B89374',  # Deep foam
    800: '#A78260',  # Dark foam
    900: '#96714C'   # Darkest foam
}

MOCHA_SHADES = {
    100: '#E8DDD1',  # Lightest mocha
    200: '#D4C3B0',  # Light mocha
    300: '#BFA98F',  # Soft mocha
    400: '#A58F6E',  # Medium mocha
    500: '#8B6F47',  # Base - Chocolatey mocha
    600: '#765E3C',  # Strong mocha
    700: '#614D31',  # Dark mocha
    800: '#4C3C26',  # Extra dark mocha
    900: '#372B1B'   # Darkest mocha
}

# RGB values for advanced usage
COLORS_RGB = {
    'cream': (245, 230, 211),
    'latte': (212, 165, 116),
    'espresso': (107, 68, 35),
    'cappuccino': (232, 213, 196),
    'mocha': (139, 111, 71)
}

# Semantic color mappings for UI components
UI_COLORS = {
    'primary': LATTE_SHADES[500],           # #D4A574 - Warm latte
    'secondary': MOCHA_SHADES[500],         # #8B6F47 - Chocolatey mocha
    'background_light': CREAM_SHADES[200],  # #FFF8F0 - Light cream
    'background_card': CAPPUCCINO_SHADES[200],  # #F5F0EA - Soft foam
    'background_sidebar': CAPPUCCINO_SHADES[300],  # #E8D5C4 - Cappuccino
    'text_primary': ESPRESSO_SHADES[500],   # #6B4423 - Rich espresso
    'text_secondary': MOCHA_SHADES[500],    # #8B6F47 - Warm mocha
    'text_light': CREAM_SHADES[100],        # #FFFFFF - Pure white
    'border': CAPPUCCINO_SHADES[500],       # #D6B59C - Subtle border
    'accent': LATTE_SHADES[600],            # #C89662 - Strong latte
    'highlight': LATTE_SHADES[700],         # #B8824D - Bold highlight
    'hover': LATTE_SHADES[100],             # #F9EFE6 - Gentle hover
    'success': LATTE_SHADES[600],           # #C89662 - Warm success
    'warning': MOCHA_SHADES[600],           # #765E3C - Caution
    'error': ESPRESSO_SHADES[700],          # #4A2F18 - Strong alert
    'info': CAPPUCCINO_SHADES[700]          # #B89374 - Gentle info
}


def get_color(color_name: str) -> str:
    """
    Get a color by name.

    Args:
        color_name: Name of the color (cream, latte, espresso, cappuccino, mocha)

    Returns:
        Hex color code
    """
    return COLORS.get(color_name, COLORS['espresso'])


def get_shade(color_family: str, shade: int) -> str:
    """
    Get a specific shade of a color.

    Args:
        color_family: Color family name (cream, latte, espresso, cappuccino, mocha)
        shade: Shade level (100-900)

    Returns:
        Hex color code
    """
    shade_maps = {
        'cream': CREAM_SHADES,
        'latte': LATTE_SHADES,
        'espresso': ESPRESSO_SHADES,
        'cappuccino': CAPPUCCINO_SHADES,
        'mocha': MOCHA_SHADES
    }

    color_map = shade_maps.get(color_family)
    if color_map:
        return color_map.get(shade, color_map[500])
    return COLORS.get(color_family, '#6B4423')


def hex_to_rgb(hex_color: str) -> tuple:
    """
    Convert hex color to RGB tuple.

    Args:
        hex_color: Hex color code (with or without #)

    Returns:
        RGB tuple (r, g, b)
    """
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """
    Convert RGB values to hex color.

    Args:
        r: Red value (0-255)
        g: Green value (0-255)
        b: Blue value (0-255)

    Returns:
        Hex color code
    """
    return f'#{r:02x}{g:02x}{b:02x}'


def get_css_variables() -> str:
    """
    Generate CSS custom properties for all coffee colors.

    Returns:
        CSS string with :root variables
    """
    css = ":root {\n"

    # Main colors
    for name, color in COLORS.items():
        css += f"  --color-{name.replace('_', '-')}: {color};\n"

    # Shades
    for shade, color in CREAM_SHADES.items():
        css += f"  --color-cream-{shade}: {color};\n"

    for shade, color in LATTE_SHADES.items():
        css += f"  --color-latte-{shade}: {color};\n"

    for shade, color in ESPRESSO_SHADES.items():
        css += f"  --color-espresso-{shade}: {color};\n"

    for shade, color in CAPPUCCINO_SHADES.items():
        css += f"  --color-cappuccino-{shade}: {color};\n"

    for shade, color in MOCHA_SHADES.items():
        css += f"  --color-mocha-{shade}: {color};\n"

    # UI semantic colors
    for name, color in UI_COLORS.items():
        css += f"  --ui-{name.replace('_', '-')}: {color};\n"

    css += "}\n"
    return css


# Coffee-themed color names for fun
COFFEE_NAMES = {
    'morning_brew': LATTE_SHADES[300],      # Light morning coffee
    'afternoon_pick_me_up': LATTE_SHADES[500],  # Perfect afternoon latte
    'evening_decaf': CAPPUCCINO_SHADES[400],    # Gentle evening drink
    'double_shot': ESPRESSO_SHADES[600],    # Strong espresso
    'caramel_drizzle': LATTE_SHADES[700],   # Sweet caramel accent
    'chocolate_swirl': MOCHA_SHADES[600],   # Rich chocolate
    'vanilla_cream': CREAM_SHADES[300],     # Smooth vanilla
    'cinnamon_sprinkle': CAPPUCCINO_SHADES[600],  # Warm spice
    'dark_roast': ESPRESSO_SHADES[800],     # Bold and intense
    'coffee_bean': ESPRESSO_SHADES[500]     # Pure coffee
}
