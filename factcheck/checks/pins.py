"""pins: every configured `[[pins]]` entry resolves to exactly one region
of its file today, and that region holds the pin's `contains` text, if it
has one. A pin that does not resolve is a hard finding."""
from ..findings import Finding
from ..pins import PinError, parse, resolve, span_text
from ..registry import check


@check('pins', order=105,
       reads={'pins': ('*',)})
def check_pins(root, cfg):
    """Reports nothing when no pins are configured."""
    try:
        pins = parse(cfg.section('pins'))
    except PinError as error:
        return [Finding(error.tag, str(cfg.source or 'config'), str(error))]
    findings = []
    for pin in pins:
        path = root / pin['file']
        try:
            lo, hi, lines = resolve(root, pin)
        except PinError as error:
            # resolve() puts the file name in its message, because the pin
            # tools print the message alone. The finding already has the
            # path, so drop it here.
            msg = str(error)
            prefix = f"{pin['file']}: "
            findings.append(Finding(
                error.tag, str(path),
                msg[len(prefix):] if msg.startswith(prefix) else msg))
            continue
        if ('contains' in pin
                and pin['contains'] not in span_text(lines, lo, hi)):
            findings.append(Finding(
                'DRIFTED PIN', str(path),
                f"pin {pin['id']!r} resolves to lines {lo}-{hi}, but its "
                f"contains-text {pin['contains']!r} is not there any more"))
    return findings
