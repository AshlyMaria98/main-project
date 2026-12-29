"""Zone 2: one simple sentence for every event type (the 'explanation' field).

explain(event) reads an event dict (with event_type, name, values, details, context)
and returns a plain-English sentence. No other state is needed.
"""
import json


def _show(v):
    return "?" if v is None else str(v)


PLAIN_TYPE = {"int": "int (a whole number)", "float": "float (a decimal number)",
              "double": "double (a decimal number)", "char": "char (a single character)"}


def _rounds(n):
    return f"{n} round" + ("" if int(n) == 1 else "s")


def _items(n):
    return f"{n} item" + ("" if int(n) == 1 else "s")


def _text(t):
    return json.dumps(t)  # printable form with quotes and \n escaped


def explain(e):
    if e.get("data_type") == "char":        # show single characters in quotes: 'b' is not the variable b
        e = dict(e)
        for k in ("previous_value", "new_value"):
            if e.get(k) not in (None, "?"):
                e[k] = f"'{e[k]}'"
    t, d, n = e["event_type"], e["details"], e["name"]
    if t == "program_start":
        return "The program starts running at main."
    if t == "variable_declaration":
        if d.get("initialized"):
            return f"The variable {n} is declared as {PLAIN_TYPE.get(e['data_type'], e['data_type'])} with the value {e['new_value']}."
        return f"The variable {n} is declared as {PLAIN_TYPE.get(e['data_type'], e['data_type'])}; it has no value yet, so it shows ?."
    if t == "variable_assignment":
        return f"{n} changes from {_show(e['previous_value'])} to {e['new_value']} by {d['expression']}."
    if t == "input_read":
        if d.get("function") == "fgets":
            return f'fgets reads the line "{d["raw_input"]}" from the input and stores it in {n}.'
        if "array_state" in d and "index" not in d:
            return f'scanf reads the word "{d["raw_input"]}" from the input and stores it in {n}.'
        return f"scanf reads {e['new_value']} from the input and stores it in {n}."
    if t == "output":
        return f"The program prints {_text(d['text'])}."
    if t == "condition_check":
        res = d["result"]
        if d["branch_taken"] == "then":
            return f"The condition {d['condition']} is true, so the code inside the if runs."
        if d["branch_taken"] == "else":
            return f"The condition {d['condition']} is false, so the code inside the else runs."
        return f"The condition {d['condition']} is {'true' if res else 'false'}, so " + \
               ("the code inside the if runs." if res else "the code inside the if is skipped.")
    if t == "loop_iteration":
        if d["loop_kind"] == "do-while" and d["iteration"] == 1:
            return "The do-while loop body runs for the first time, before any check."
        return f"Round {d['iteration']} of the {d['loop_kind']} loop starts because {d['condition']} is true."
    if t == "loop_exit":
        why = {"condition_false": f"{d['condition']} became false", "break": "a break statement ran",
               "return": "the function returned"}[d.get("reason", "condition_false")]
        return f"The {d['loop_kind']} loop ends after {_rounds(d['total_iterations'])} because {why}."
    if t == "array_declaration":
        full = bool(d["initialized_indices"]) and len(d["initialized_indices"]) == d["size"]
        if full and all(v == "0" for v in d["array_state"]):
            start = "all elements start as 0"
        elif full:
            start = "it starts as [" + ", ".join(d["array_state"]) + "]"
        else:
            start = "no element has a value yet"
        return f"The array {n} is declared with room for {d['size']} elements, numbered 0 to {int(d['size']) - 1}; {start}."
    if t == "array_access":
        return f"The program reads {d['array_name']}[{d['index']}], which is {d['value']}."
    if t == "array_update":
        return f"{d['array_name']}[{d['index']}] changes from {_show(e['previous_value'])} to {e['new_value']}."
    if t == "swap":
        return (f"{d['array_name']}[{d['index_a']}] and {d['array_name']}[{d['index_b']}] are swapped: "
                f"{d['value_a']} and {d['value_b']} trade places.")
    if t == "function_call":
        args = ", ".join(f"{a['name']} = {a['value']}" for a in d["arguments"])
        return f"{d['caller']} calls the function {d['callee']}" + (f" with {args}." if args else " with no arguments.")
    if t == "function_return":
        if d["return_value"] is None:
            return f"The function {d['callee']} finishes and control goes back to {d['returned_to']}."
        return f"The function {d['callee']} returns {d['return_value']} to {d['returned_to']}."
    if t == "string_operation":
        op, a, r = d["operation"], d["arguments"], d["result"]
        if op == "strlen":
            return f'strlen counts the characters in "{a[0]}", up to the end marker, and gets {r}.'
        if op == "strcspn":
            return f'strcspn counts the characters of "{a[0]}" until it finds one of "{a[1]}": {r}.'
        if op == "strcmp":
            how = "the two strings are equal" if r == "0" else (
                "the first comes before the second" if r.startswith("-") else "the first comes after the second")
            return f'strcmp compares "{a[0]}" and "{a[1]}": {how} ({r}).'
        if op == "strcpy":
            return f'strcpy copies the text "{a[0]}" into {n}.'
        return f"The program performs {op} on a string and gets {_show(r)}."
    if t == "stack_push":
        if not d["success"]:
            what = "a value" if d["value"] is None else d["value"]
            return f"Pushing {what} onto {d['stack_name']} fails because the stack is full (this is called overflow)."
        return f"{d['value']} is pushed onto the stack {d['stack_name']}, which now holds {_items(len(d['stack_state']))}."
    if t == "stack_pop":
        if not d["success"]:
            return f"Popping from {d['stack_name']} fails because the stack is empty (this is called underflow)."
        return f"{d['value']} is popped from the top of the stack {d['stack_name']}, which now holds {_items(len(d['stack_state']))}."
    if t == "queue_enqueue":
        if not d["success"]:
            what = "a value" if d["value"] is None else d["value"]
            return f"Adding {what} to {d['queue_name']} fails because the queue is full (this is called overflow)."
        return f"{d['value']} is added at the rear of the queue {d['queue_name']}, which now holds {_items(d['size'])}."
    if t == "queue_dequeue":
        if not d["success"]:
            return f"Removing from {d['queue_name']} fails because the queue is empty (this is called underflow)."
        return f"{d['value']} is removed from the front of the queue {d['queue_name']}, which now holds {_items(d['size'])}."
    if t == "line_step":
        return f"Line {e['line']} runs."
    if t == "program_error":
        return f"The program stops with an error: {d['message']}"
    if t == "program_end":
        return f"The program ends with exit code {d['exit_code']}."
    raise ValueError(f"no explanation template for event type {t!r}")
