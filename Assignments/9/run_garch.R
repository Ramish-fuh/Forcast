suppressPackageStartupMessages({library(rugarch); library(xts); library(quantmod)})

root <- "/Users/shuramish/Documents/Harvard/Forcast/Assignments/9"
x <- read.csv(file.path(root, "work/raw/TSLA_daily.csv"))
x$date <- as.Date(x$date)
prices <- xts(x$adjusted, order.by=x$date)
returns <- na.omit(100 * dailyReturn(prices, type="log"))

specs <- list(
  "GARCH(1,1), no mean" = ugarchspec(
    variance.model=list(model="sGARCH", garchOrder=c(1,1)),
    mean.model=list(armaOrder=c(0,0), include.mean=FALSE),
    distribution.model="norm"),
  "GARCH(1,1) + ARMA(1,1)" = ugarchspec(
    variance.model=list(model="sGARCH", garchOrder=c(1,1)),
    mean.model=list(armaOrder=c(1,1), include.mean=TRUE),
    distribution.model="norm"),
  "GARCH-M(1,1) + ARMA(1,1)" = ugarchspec(
    variance.model=list(model="sGARCH", garchOrder=c(1,1)),
    mean.model=list(armaOrder=c(1,1), include.mean=TRUE, archm=TRUE),
    distribution.model="norm")
)

fits <- lapply(specs, function(s) ugarchfit(spec=s, data=returns, solver="hybrid"))
metrics <- do.call(rbind, lapply(seq_along(fits), function(i) {
  f <- fits[[i]]; ic <- infocriteria(f)
  data.frame(model=names(fits)[i], loglik=likelihood(f), AIC=ic[1], BIC=ic[2],
             convergence=f@fit$convergence, persistence=persistence(f))
}))
write.csv(metrics, file.path(root,"work/part_b_garch_metrics.csv"), row.names=FALSE)

coefs <- do.call(rbind, lapply(seq_along(fits), function(i) {
  z <- as.data.frame(fits[[i]]@fit$matcoef); z$term <- rownames(z); rownames(z) <- NULL
  z$model <- names(fits)[i]; z
}))
write.csv(coefs, file.path(root,"work/part_b_garch_coefficients.csv"), row.names=FALSE)

forecasts <- do.call(rbind, lapply(seq_along(fits), function(i) {
  fc <- ugarchforecast(fits[[i]], n.ahead=100)
  sig <- as.numeric(sigma(fc)); mu <- as.numeric(fitted(fc))
  data.frame(model=names(fits)[i], horizon=1:100, mean_return=mu,
             sigma=sig, conditional_variance=sig^2)
}))
write.csv(forecasts, file.path(root,"work/part_b_garch_forecasts.csv"), row.names=FALSE)

# Further Inspection: heavy-tailed innovations, a natural extension for equity returns.
t_spec <- ugarchspec(
  variance.model=list(model="sGARCH", garchOrder=c(1,1)),
  mean.model=list(armaOrder=c(1,1), include.mean=TRUE),
  distribution.model="std")
t_fit <- ugarchfit(spec=t_spec, data=returns, solver="hybrid")
t_ic <- infocriteria(t_fit)
t_metrics <- data.frame(model="GARCH(1,1) + ARMA(1,1), Student-t", loglik=likelihood(t_fit),
                        AIC=t_ic[1], BIC=t_ic[2], convergence=t_fit@fit$convergence,
                        persistence=persistence(t_fit))
write.csv(rbind(metrics,t_metrics),file.path(root,"work/part_b_garch_extended_metrics.csv"),row.names=FALSE)

diag_rows <- do.call(rbind,lapply(seq_along(fits),function(i){
  z <- residuals(fits[[i]],standardize=TRUE)
  q1 <- Box.test(as.numeric(z),lag=20,type="Ljung-Box",fitdf=0)
  q2 <- Box.test(as.numeric(z)^2,lag=20,type="Ljung-Box",fitdf=0)
  data.frame(model=names(fits)[i], LB_resid_p=q1$p.value, LB_sq_resid_p=q2$p.value)
}))
write.csv(diag_rows,file.path(root,"work/part_b_garch_diagnostics.csv"),row.names=FALSE)

cat("observations",length(returns),"from",as.character(start(returns)),"to",as.character(end(returns)),"\n")
print(metrics)
print(t_metrics)
