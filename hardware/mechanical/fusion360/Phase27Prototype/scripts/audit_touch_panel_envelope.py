"""Read-only Fusion bounding-box screen for the proposed 7C20 touch panel.

The hypothetical cuboid is NOT a Fusion body or a physical panel model.
It is centred in XY and front-aligned in Z to the current 8N20 max-envelope
occurrence. Its depth uses the HOTHMI 7C20 published maximum. Box overlap is
conservative and does not constitute a BRep interference or fit certificate.
"""
import adsk.core
import adsk.fusion


def run(_context: str):
    design = adsk.fusion.Design.cast(adsk.core.Application.get().activeProduct)
    root = design.rootComponent
    target_panel = 'HOTHMI_MAX_RIGID_ENVELOPE_86p81x51p52x3p8:1'
    target_pcb = 'REFERENCE_current_UNIFIED_PCB_SUBSTRATE_NO_COMPONENT_HEIGHTS:1'
    target_lens = 'Cover_Lens_UNSELECTED_0p5mm:1'
    target_battery = 'Nominal_605090_50x90x6_NOT_FINISHED_PACK:1'
    occurrences = list(root.allOccurrences)
    panel = next(o for o in occurrences if o.fullPathName.endswith(target_panel))
    pcb = next(o for o in occurrences if o.fullPathName.endswith(target_pcb))
    lens = next(o for o in occurrences if o.fullPathName.endswith(target_lens))
    battery = next(o for o in occurrences if o.fullPathName.endswith(target_battery))

    def bounds(o):
        b = o.boundingBox
        return ([10*b.minPoint.x, 10*b.minPoint.y, 10*b.minPoint.z],
                [10*b.maxPoint.x, 10*b.maxPoint.y, 10*b.maxPoint.z])

    pmin,pmax=bounds(panel); bmin,bmax=bounds(pcb)
    lens_min,lens_max=bounds(lens); batt_min,batt_max=bounds(battery)
    centre=[(pmin[0]+pmax[0])/2, (pmin[1]+pmax[1])/2]
    dims=[92.7,56.2,5.4]
    proposed_min=[centre[0]-dims[0]/2,centre[1]-dims[1]/2,pmin[2]]
    proposed_max=[proposed_min[i]+dims[i] for i in range(3)]
    overlap=[max(0,min(proposed_max[i],bmax[i])-max(proposed_min[i],bmin[i])) for i in range(3)]
    print('Active document:', adsk.core.Application.get().activeDocument.name)
    print('Existing panel bounds mm:',pmin,pmax)
    print('PCB substrate bounds mm:',bmin,bmax)
    print('Hypothetical touch maximum bounds mm:',proposed_min,proposed_max)
    print('Conservative box overlap XYZ mm:',overlap)
    # An alternative datum replaces the old lens allocation with the bonded
    # touch panel's front. It does not establish that the actual glass is flush
    # with the exterior, or that its structure may occupy this space.
    front_aligned_bottom=lens_min[2]+dims[2]
    pcb_shift_required=max(0,front_aligned_bottom-bmin[2])
    pcb_shift_before_battery=max(0,batt_min[2]-bmax[2])
    remaining=max(0,pcb_shift_required-pcb_shift_before_battery)
    print('Existing lens bounds mm:',lens_min,lens_max)
    print('Nominal unselected 605090 battery bounds mm:',batt_min,batt_max)
    print('If touch front replaces old lens front, max panel rear Z mm:',front_aligned_bottom)
    print('PCB rearward translation required for box separation mm:',pcb_shift_required)
    print('PCB rearward translation to nominal battery box mm:',pcb_shift_before_battery)
    print('Residual after that translation mm:',remaining)
    print('Both placements are assumed-datum bounding-box screens, not precise solids or physical tests.')
    print('No space for required clearances, actual pack/protection, component heights, motion or tolerances is included.')
