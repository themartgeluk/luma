# Reactive state and events

state(initial_value) creates a State object. Read state.value and call state.update(new_value) to publish a change. Bound text labels and list_view components subscribe to that State and update when it changes. Subscribers are notified synchronously; only the affected bound labels or list views are updated.

Pass a LUMA function to button as its handler. For parameterized list actions, pass a list of callback arguments after the handler. Event handlers run through Interpreter.invoke_luma, preserving LUMA lexical closures and runtime diagnostics. Exceptions are reported to stderr and shown in an application error dialog.

Mutating a list or object in place does not automatically publish a state change. Call state.update(the_mutated_value) afterward. State is currently single-threaded and intended for UI-thread updates.
