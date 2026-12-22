# Oracle for test/run_tests.py: the R package did on the same made-up panel. Writes estimates to a scratch folder
# that run_tests.py deletes; nothing from here is printed or logged.
suppressMessages(library(did))
args <- commandArgs(trailingOnly = TRUE)
infile <- args[1]; outdir <- args[2]; control <- args[3]; method <- args[4]; base <- args[5]; usecov <- args[6]
d <- read.csv(infile, comment.char = "#")
d$G <- as.numeric(d$G); d$period <- as.numeric(d$period)
fx <- if (usecov == "1") ~ x1 + x2 else ~ 1
set.seed(1)
log_msgs <- character(0)
r <- withCallingHandlers(
  att_gt(yname = "y", tname = "period", idname = "unit", gname = "G", xformla = fx, data = d,
         control_group = control, est_method = method, base_period = base, bstrap = FALSE, cband = FALSE,
         panel = TRUE, allow_unbalanced_panel = FALSE),
  message = function(m) { log_msgs <<- c(log_msgs, conditionMessage(m)); invokeRestart("muffleMessage") },
  warning = function(w) { log_msgs <<- c(log_msgs, conditionMessage(w)); invokeRestart("muffleWarning") })
write.csv(data.frame(group = r$group, period = r$t, att = r$att, se = r$se), file.path(outdir, "cells.csv"),
          row.names = FALSE)
s <- aggte(r, type = "simple", bstrap = FALSE)
dy <- aggte(r, type = "dynamic", min_e = -12, max_e = 12, bstrap = FALSE, cband = FALSE)
write.csv(data.frame(att = s$overall.att, se = s$overall.se, n = r$n), file.path(outdir, "simple.csv"), row.names = FALSE)
write.csv(data.frame(e = dy$egt, att = dy$att.egt, se = dy$se.egt), file.path(outdir, "dynamic.csv"), row.names = FALSE)
writeLines(log_msgs, file.path(outdir, "messages.txt"))
