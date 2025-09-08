import re
import os
import glob
import numpy as np
import matplotlib.pyplot as plt
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from mw_plot import MWSkyMap
import pyregion

plt.rcParams['text.usetex'] = True
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = ['Computer Modern Serif']

# Load background images
def load_background_fits(fits_path):
    with fits.open(fits_path) as hdul:
        data = hdul[0].data
    return data

def load_background_png(png_path):
    img = plt.imread(png_path)
    return img



def parse_region_file(filepath):
    """Parse DS9 region file and extract RA, Dec, and radius in degrees."""
    coords = []
    with open(filepath, 'r') as file:
        for line in file:
            if line.startswith('ellipse('):
                match = re.search(r'ellipse\(([^,]+),([^,]+),([^d]+)d', line)
                if match:
                    ra_str = match.group(1).strip()
                    dec_str = match.group(2).strip()
                    radius_deg = float(match.group(3).strip())
                    coords.append((ra_str, dec_str, radius_deg))
    return coords

def convert_to_galactic(ra_str, dec_str):
    """Convert RA/Dec strings to galactic coordinates."""
    coord = SkyCoord(ra_str, dec_str, unit=(u.hourangle, u.deg), frame='fk5')
    return coord.galactic.l.deg, coord.galactic.b.deg



def read_beam_ellipses_from_region_file(region_file):
    region = pyregion.open(region_file)
    beam_coords = []
    beam_radii = []

    for shape in region:
        if shape.name == 'ellipse':
            ra_deg = Angle(shape.coord_list[0], unit=u.hourangle).deg
            dec_deg = shape.coord_list[1]
            radius_deg = shape.coord_list[2]  # major axis in degrees
            coord = SkyCoord(ra=ra_deg * u.deg, dec=dec_deg * u.deg, frame='fk5')
            galactic_coord = coord.galactic
            beam_coords.append(galactic_coord)
            beam_radii.append(radius_deg)

    return beam_coords, beam_radii


#def plot_beam_fields_on_mw_map(region_files, background=None, background_label=None, projection=None, zoom=False):

def plot_beam_fields_on_mw_map(region_files, background=None, background_label=None, projection=None, zoom=False, is_fits=True):

    """Plot beam ellipses from region files onto a multi-wavelength sky map."""

    fig, ax = plt.subplots(figsize=(12, 12))
    if is_fits:
        ax.imshow((background), origin='lower', cmap='gray', extent=[-180, 180, -90, 90], clim=(0.1, 110))
    else:
        ax.imshow(background, extent=[-180, 180, -90, 90])


    
    mpl_proj = projection if projection != 'equirectangular' else None
    #fig = plt.figure(figsize=(12, 12))
    #ax = fig.add_subplot(111, projection=mpl_proj) if projection else fig.add_subplot(111)
    
    #mw = MWSkyMap(grayscale=False, background=background, projection=projection)
    #mw.initialize_mwplot(fig=fig, ax=ax)
    
    for region_file in region_files:

        field_name = os.path.splitext(os.path.basename(region_file))[0]
        print(field_name)
        beams = parse_region_file(region_file)

        l_vals = []
        b_vals = []
        for ra_str, dec_str, radius_deg in beams:
            l_deg, b_deg = convert_to_galactic(ra_str, dec_str)
            
            if l_deg > 180.0:
                l_deg -= 360.0
            l_vals.append(l_deg)
            b_vals.append(b_deg)
            l_deg *= -1 #I DONT KNOW WHY THIS IS NEEDED
            circle = plt.Circle(
                (l_deg, b_deg),
                radius_deg,
                edgecolor='red',
                facecolor='none',
                lw=0.8,
                zorder=100000
            )
            ax.add_patch(circle)


        # Determine label position
        l_center = np.mean(l_vals)
        b_center = np.mean(b_vals)
        if b_center >= 0:
            b_label = max(b_vals) + 1.0
        else:
            b_label = min(b_vals) - 1.0

        #ax.text(l_center, b_center, field_name.replace('_footprint', '').replace('_', ' '), ha='center', va='center', fontsize=8, color='red', bbox=dict(facecolor='white', alpha=0.5)) #va='bottom' if b_center >= 0 else 'top'

    ax.set_xlim(-60, 60)
    ax.set_ylim(-30, 30)

    ax.set_xlabel('Galactic Longitude (deg)')
    ax.set_ylabel('Galactic Latitude (deg)')

    ticks = ax.get_xticks()
    ax.set_xticklabels([int(t) for t in ticks[::-1]])

    suffix = "_zoom" if zoom else ""
    plt.savefig(f"lotrun_skymap_{background_label}{suffix}.png", dpi=300, bbox_inches='tight', transparent=True)
    plt.savefig(f"lotrun_skymap_{background_label}{suffix}.pdf", bbox_inches='tight', transparent=True)
    plt.close()
    
# Locate all DS9 region files
region_files = sorted(glob.glob("regions/LTR*.reg"))
print(len(region_files))

# Plot maps with different backgrounds
backgrounds = ["Color flux map for I/355/gaiadr3 (Gaia DR3)", "Rapid ASKAP Continuum Survey Epoch 1 Mid Stokes I (1367.5 MHz)",  "CDS/P/Finkbeiner","2MASS color J (1.23um), H (1.66um), K (2.16um)"]
#backgrounds = ["CDS/P/DM/flux-color-Rp-G-Bp/I/355/gaiadr3", "CSIRO/P/RACS/low/I", "CDS/P/Finkbeiner", "CDS/P/2MASS/color"]


h_alpha_fits_path = 'Halpha_map.fits'
gaia_png_path = 'gaia.png'

# Load and plot H-alpha background
halpha_data = load_background_fits(h_alpha_fits_path)
slabel = "Halpha"

plot_beam_fields_on_mw_map(region_files, background=halpha_data, background_label=slabel, zoom=True, projection='equirectangular')
halpha_data = None

gaia_data = load_background_png(gaia_png_path)
slabel = "Gaia"
plot_beam_fields_on_mw_map(region_files, background=gaia_data, background_label=slabel, zoom=True, projection='equirectangular', is_fits=False)
gaia_data = None
sys.exit()
slabels = ["Gaia", "RACS", "Halpha", "2MASS"]
for background, slabel in zip(backgrounds, slabels):
    print(background)
    # Plot zoomed maps
    try:
        plot_beam_fields_on_mw_map(region_files, background=background, background_label=slabel, zoom=True, projection='equirectangular')
        plot_beam_fields_on_mw_map(region_files, background=background, background_label=slabel, projection='aitoff')        
        print(slabel)
    except:
        pass
    
    # Plot all sky maps
    

