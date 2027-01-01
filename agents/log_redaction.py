"""Secret-aware logging formatters."""

import copy
import logging


class RedactingFormatter(logging.Formatter):
    """Wrap an existing formatter and protect known secrets."""

    def __init__(self, formatter, secrets_manager):

        super().__init__()

        self.formatter = formatter

        self.secrets_manager = secrets_manager

    def format(self, record):

        safe_record = copy.copy(record)

        # Resolve formatted logging arguments.
        safe_record.msg = self.secrets_manager.redact(
            record.getMessage()
        )

        safe_record.args = ()

        # Protect exception tracebacks.
        if record.exc_info:

            exception_text = (
                self.formatter.formatException(
                    record.exc_info
                )
            )

            safe_record.exc_text = (
                self.secrets_manager.redact(
                    exception_text
                )
            )

            safe_record.exc_info = None

        elif record.exc_text:

            safe_record.exc_text = (
                self.secrets_manager.redact(
                    record.exc_text
                )
            )

        # Protect stack information.
        if record.stack_info:

            safe_record.stack_info = (
                self.secrets_manager.redact(
                    record.stack_info
                )
            )

        return self.formatter.format(
            safe_record
        )
