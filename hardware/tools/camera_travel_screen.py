"""Calculate screw-speed targets; this is not a loaded motor prediction."""
import argparse


def screen(travel_mm, lead_mm, no_load_rpm, target_s):
    if min(travel_mm, lead_mm, no_load_rpm, target_s) <= 0:
        raise ValueError('all inputs must be positive')
    return {
        'required_rpm': travel_mm * 60 / (lead_mm * target_s),
        'ideal_no_load_seconds': travel_mm * 60 / (lead_mm * no_load_rpm),
        'required_fraction_of_no_load': travel_mm * 60 / (lead_mm * target_s * no_load_rpm),
    }


def linear_current_screen(required_rpm, no_load_rpm, no_load_ma, stall_ma):
    """Illustrative steady-state straight-line DC motor model, not a rating.

    Uses catalogue no-load and stall endpoints; ignores acceleration, gearbox
    losses, drive voltage drops, temperature, and motor-to-motor variation.
    """
    if no_load_rpm <= 0 or no_load_ma < 0 or stall_ma <= no_load_ma:
        raise ValueError('invalid motor endpoint values')
    if not 0 <= required_rpm <= no_load_rpm:
        raise ValueError('speed must be between zero and no-load speed')
    current = no_load_ma + (stall_ma - no_load_ma) * (1 - required_rpm / no_load_rpm)
    return {'estimated_current_ma': current, 'fraction_of_stall_current': current / stall_ma}


def stepper_rate_screen(travel_mm, lead_mm, gear_ratio, full_steps, target_s):
    """Average full-step rate only; does not establish motor torque or timing."""
    if min(travel_mm, lead_mm, gear_ratio, full_steps, target_s) <= 0:
        raise ValueError('all inputs must be positive')
    steps = travel_mm / lead_mm * gear_ratio * full_steps
    return {'full_steps': steps, 'average_steps_per_second': steps / target_s,
            'average_motor_rpm': steps / full_steps / target_s * 60}


def stepper_emf_screen(steps_per_second, back_emf_v_per_kstep_s):
    """Manufacturer nominal amplitude interpolation; not winding voltage or torque."""
    if steps_per_second < 0 or back_emf_v_per_kstep_s <= 0:
        raise ValueError('invalid speed or back-EMF constant')
    return steps_per_second * back_emf_v_per_kstep_s / 1000


def nominal_sense_current(reference_v, sense_ohm):
    """Ideal STSPIN220 full-step comparator threshold, excluding errors."""
    if reference_v <= 0 or sense_ohm <= 0:
        raise ValueError('reference and sense resistance must be positive')
    return reference_v / sense_ohm


def symmetric_ramp_screen(travel_mm, lead_mm, peak_rpm, ramp_s):
    """Optimistic symmetric acceleration/deceleration profile, not a motor model.

    Peak speed is assumed attainable under load; acceleration is linear. If the
    distance is too short to reach peak speed, use a triangular speed profile.
    """
    import math
    if min(travel_mm, lead_mm, peak_rpm) <= 0 or ramp_s < 0:
        raise ValueError('travel, lead and peak speed must be positive; ramp must be nonnegative')
    velocity = lead_mm * peak_rpm / 60
    if ramp_s == 0:
        return {'seconds': travel_mm / velocity, 'profile': 'instantaneous', 'peak_rpm': peak_rpm}
    acceleration = velocity / ramp_s
    if travel_mm < velocity * ramp_s:
        seconds = 2 * math.sqrt(travel_mm / acceleration)
        return {'seconds': seconds, 'profile': 'triangular',
                'peak_rpm': acceleration * seconds / 2 * 60 / lead_mm}
    return {'seconds': travel_mm / velocity + ramp_s, 'profile': 'trapezoidal', 'peak_rpm': peak_rpm}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--travel-mm', type=float, default=12)
    parser.add_argument('--lead-mm', type=float, default=0.4)
    parser.add_argument('--no-load-rpm', type=float, default=2500)
    parser.add_argument('--target-s', type=float, default=1)
    parser.add_argument('--ramp-s', type=float, default=0.1,
                        help='assumed time for each linear acceleration/deceleration ramp')
    args = parser.parse_args()
    for name, value in screen(args.travel_mm, args.lead_mm, args.no_load_rpm, args.target_s).items():
        print(f'{name}: {value:.4f}')
    if args.no_load_rpm == 2500:
        required = screen(args.travel_mm, args.lead_mm, args.no_load_rpm, args.target_s)['required_rpm']
        if required <= args.no_load_rpm:
            current = linear_current_screen(required, 2500, 35, 400)
            print(f"Pololu 2357 illustrative steady current: {current['estimated_current_ma']:.1f} mA; "
                  f"{100 * current['fraction_of_stall_current']:.1f}% of stall")
            print('Pololu generally recommends 25% or less of stall current for brushed DC motors.')
    ramp = symmetric_ramp_screen(args.travel_mm, args.lead_mm, args.no_load_rpm, args.ramp_s)
    print(f"assumed_ramped_profile: {ramp['profile']}; {ramp['seconds']:.4f} s; peak {ramp['peak_rpm']:.1f} rpm")
    print('Ideal only: excludes load, startup, supply, friction and mechanical losses.')
