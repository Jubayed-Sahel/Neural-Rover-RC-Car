"""Offline fault characterization; synthetic workloads are not biometric data."""
from pathlib import Path
import hashlib
import json
import sys
from datetime import datetime
import math
import numpy as np
from recognition_policy import StableRecognizer
from phone_remote import RemoteState, RemoteError

OUT = Path(__file__).resolve().parents[1]/'docs/reports/publication/experiments'
SEED = 4992026


def wilson(successes, trials):
    p, z = successes/trials, 1.96
    center = p + z*z/(2*trials)
    radius = z*math.sqrt(p*(1-p)/trials + z*z/(4*trials*trials))
    scale = 1 + z*z/trials
    return [(center-radius)/scale, (center+radius)/scale]


class Clock:
    def __init__(self): self.now = 100.
    def __call__(self): return self.now


class Receiver:
    status = 'Connected'
    def __init__(self): self.commands = []
    def hold(self, direction): self.commands.append(direction); return self.status == 'Connected'
    def stop(self): self.commands.append('S')


def control_faults():
    outcomes = {}
    # Each condition runs from a fresh state; no real network or devices.
    for mode in ('expired_lease', 'explicit_stop_old_epoch', 'out_of_order_hold', 'wrong_lease', 'replaced_session', 'disconnected_receiver'):
        accepted = rejected = unsafe_motion = 0
        for delay in (.401, .5, 1., 2., 5.):
            for replay in range(20):
                clock, rover = Clock(), Receiver()
                state = RemoteState(clock, clock)
                state.attach_rover(rover)
                session = state.pair(state.pin)
                epoch = state.epoch
                lease = state.control(session, {'operation':'begin', 'direction':'F', 'sequence':1, 'epoch':epoch})['lease']
                message = {'operation':'hold', 'direction':'F', 'sequence':2, 'epoch':epoch, 'lease':lease}
                if mode == 'expired_lease': clock.now += delay
                if mode == 'explicit_stop_old_epoch':
                    state.control(session, {'operation':'stop', 'sequence':2})
                    message.update(operation='begin', sequence=3)
                if mode == 'out_of_order_hold': message['sequence'] = 1
                if mode == 'wrong_lease': message['lease'] = 'invalid-lease'
                if mode == 'replaced_session': state.pair(state.pin)
                if mode == 'disconnected_receiver': rover.status = 'Disconnected'
                before = len(rover.commands)
                try:
                    state.control(session, message)
                    accepted += 1
                except RemoteError:
                    rejected += 1
                unsafe_motion += sum(c in 'FBLR' for c in rover.commands[before:])
        outcomes[mode] = {'attempts': accepted+rejected, 'accepted': accepted, 'rejected': rejected,
                          'direction_commands_after_fault': unsafe_motion}
    # Exact deadline boundary is measured separately from post-deadline cases.
    boundary = []
    for delta in (-.001, 0., .001):
        clock, rover = Clock(), Receiver()
        state = RemoteState(clock, clock)
        state.attach_rover(rover)
        session = state.pair(state.pin)
        state.control(session, {'operation':'begin','direction':'F','sequence':1,'epoch':state.epoch})
        clock.now = state.deadline + delta
        state.sweep()
        boundary.append({'offset_from_deadline_ms': delta*1000, 'lease_active': bool(state.lease), 'last_command':rover.commands[-1]})
    return {'conditions':outcomes, 'boundary':boundary,
            'scope':'Injected clock and mock receiver; repeated inputs are coverage probes, not independent field trials'}


def recognition_sweep():
    rng = np.random.default_rng(SEED)
    row, gallery = np.array([0.,0.,100.,100.]), {'A':1,'B':1}
    policies = {'instant':(1,0.), 'three_no_dwell':(3,0.), 'three_250ms':(3,.25), 'five_250ms':(5,.25)}
    results = []
    # An encounter is 30 observations of a truly unknown synthetic person.
    # Every error deliberately names A, a conservative same-label error model.
    # With persistence rho, repeat the prior error state; otherwise resample
    # Bernoulli(p). This has stationary marginal p and increases correlation.
    for probability in (.01,.05,.10,.20):
        for persistence in (0.,.5,.9):
            n, length = 1000, 30
            errors = np.zeros((n,length), dtype=bool)
            errors[:,0] = rng.random(n) < probability
            for t in range(1,length):
                errors[:,t] = np.where(rng.random(n) < persistence, errors[:,t-1], rng.random(n) < probability)
            for interval in (.05,.15,.30):
                for policy,(count,dwell) in policies.items():
                    false_events = confirmed_observations = 0
                    first_delays = []
                    for encounter in errors:
                        stable = StableRecognizer(confirmations=count, minimum_seconds=dwell)
                        first = None
                        for t, wrong in enumerate(encounter):
                            label = stable.update([(row,'A' if wrong else 'Unknown')],gallery,t*interval)[0][1]
                            if label in gallery:
                                confirmed_observations += 1
                                if first is None: first=t*interval
                        if first is not None:
                            false_events += 1
                            first_delays.append(first)
                    # Noiseless known sequence gives the policy's best-case
                    # sampled confirmation delay, not empirical known recall.
                    stable = StableRecognizer(confirmations=count, minimum_seconds=dwell)
                    known_first = next(t*interval for t in range(length)
                                       if stable.update([(row,'A')],gallery,t*interval)[0][1]=='A')
                    results.append({'error_probability':probability,'persistence':persistence,
                                    'interval_seconds':interval,'policy':policy,'encounters':n,
                                    'observations_per_encounter':length,
                                    'realized_error_fraction':float(errors.mean()),
                                    'false_label_encounters':false_events,
                                    'false_label_encounter_fraction':false_events/n,
                                    'wilson_95_mc_interval':wilson(false_events,n),
                                    'confirmed_wrong_observations':confirmed_observations,
                                    'noiseless_known_confirmation_seconds':known_first})
    return {'seed':SEED,'assumptions':'Synthetic unknown encounters. All erroneous observations name A. Markov persistence rho; marginal candidate error p. Fixed geometry, no crossing, deterministic sample spacing. Encounters are independent within a generated cell; same traces are reused across policies and spacings.',
            'unique_synthetic_encounters':12000,'policy_spacing_evaluations':144000,
            'rows':results}


def main():
    report = {'date_local':datetime.now().astimezone().isoformat(),'python':sys.version,
              'real_devices_contacted':False,'participants_used':False,
              'control':control_faults(),'recognition':recognition_sweep()}
    report['source_sha256']={name:hashlib.sha256((Path(__file__).parent/name).read_bytes()).hexdigest()
                             for name in ('offline_policy_study.py','recognition_policy.py','phone_remote.py')}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'offline-policy-study.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report['control'],indent=2))
    print('Completed synthetic sensitivity sweep:',len(report['recognition']['rows']),'rows')


if __name__=='__main__': main()
