suppressPackageStartupMessages({library(xts); library(zoo); library(urca)})
options(xts.message.period.apply.mean=FALSE)
root <- "/Users/shuramish/Documents/Harvard/Forcast/Assignments/10"

read_fred <- function(file, name) {
  d <- read.csv(file.path(root,"work/raw",file), na.strings=c(".",""))
  xts(as.numeric(d[[2]]), order.by=as.Date(d[[1]]), tzone="UTC")
}
m_raw <- read_fred("MORTGAGE30US.csv","m30")
t_raw <- read_fred("DGS10.csv","t10")
last_complete <- as.Date(format(Sys.Date(),"%Y-%m-01")) - 1

monthly_last <- function(x) to.monthly(na.omit(x), indexAt="lastof", OHLC=FALSE)
m_last <- monthly_last(m_raw); t_last <- monthly_last(t_raw)
d <- na.omit(merge(m_last,t_last,join="inner")); colnames(d) <- c("m30","t10")
d <- d["1971-04-01/"]; d <- d[index(d) <= last_complete]
d$ec <- d$m30-d$t10
write.csv(data.frame(date=as.Date(index(d)),coredata(d)),file.path(root,"work/monthly_rates.csv"),row.names=FALSE)

unit_tests <- function(x,name,det="trend") {
  x <- na.omit(x)
  adf <- ur.df(as.numeric(x),type=det,lags=12,selectlags="AIC")
  adf_stat <- as.numeric(adf@teststat[1]); adf_cv <- as.numeric(adf@cval[1,"5pct"])
  gls_model <- if(det=="trend") "trend" else "constant"
  gls <- ur.ers(as.numeric(x),type="DF-GLS",model=gls_model,lag.max=12)
  gls_stat <- as.numeric(gls@teststat); gls_cv <- as.numeric(gls@cval[1,"5pct"])
  rbind(
    data.frame(series=name,test="ADF",statistic=adf_stat,critical_5pct=adf_cv,reject_5pct=adf_stat<adf_cv),
    data.frame(series=name,test="DF-GLS",statistic=gls_stat,critical_5pct=gls_cv,reject_5pct=gls_stat<gls_cv)
  )
}
tests <- rbind(unit_tests(d$m30,"m30","trend"),unit_tests(d$t10,"t10","trend"),unit_tests(d$ec,"ec","drift"),
               unit_tests(diff(d$m30),"diff(m30)","drift"),unit_tests(diff(d$t10),"diff(t10)","drift"))
write.csv(tests,file.path(root,"work/stationarity_tests.csv"),row.names=FALSE)

ecm_frame <- function(z,p) {
  out <- merge(diff(z$m30),diff(z$t10),lag(z$ec,1))
  colnames(out) <- c("dm30","dt10","ec_lag")
  if(p>0) for(i in 1:p) {
    out <- merge(out,lag(diff(z$m30),i),lag(diff(z$t10),i))
    colnames(out)[(ncol(out)-1):ncol(out)] <- c(paste0("dm30_l",i),paste0("dt10_l",i))
  }
  na.omit(out)
}
fit_ecm <- function(z,p) {
  f <- as.data.frame(ecm_frame(z,p)); rhs <- setdiff(names(f),c("dm30","dt10"))
  fm <- lm(as.formula(paste("dm30 ~",paste(rhs,collapse=" + "))),data=f)
  ft <- lm(as.formula(paste("dt10 ~",paste(rhs,collapse=" + "))),data=f)
  list(m=fm,t=ft,data=f,aic=AIC(fm)+AIC(ft))
}

lag_grid <- do.call(rbind,lapply(1:12,function(p){q<-fit_ecm(d,p);data.frame(diff_lags=p,AIC_total=q$aic)}))
selected_p <- lag_grid$diff_lags[which.min(lag_grid$AIC_total)]
fit <- fit_ecm(d,selected_p)
write.csv(lag_grid,file.path(root,"work/ecm_lag_selection.csv"),row.names=FALSE)
coef_table <- function(model,equation) {
  x<-as.data.frame(summary(model)$coefficients); x$term<-rownames(x); rownames(x)<-NULL
  names(x)<-c("estimate","std_error","t_value","p_value","term")
  x$equation<-equation; x[,c("equation","term","estimate","std_error","t_value","p_value")]
}
coefs <- rbind(coef_table(fit$m,"Delta m30"),coef_table(fit$t,"Delta t10"))
write.csv(coefs,file.path(root,"work/ecm_coefficients.csv"),row.names=FALSE)

# Johansen trace test as a separate robustness check.
jo <- ca.jo(as.matrix(d[,c("m30","t10")]),type="trace",ecdet="const",K=selected_p+1,spec="transitory")
johansen <- data.frame(hypothesis=c("r <= 1","r = 0"),trace_stat=as.numeric(jo@teststat),
                       critical_10=jo@cval[,"10pct"],critical_5=jo@cval[,"5pct"],critical_1=jo@cval[,"1pct"])
write.csv(johansen,file.path(root,"work/johansen_trace.csv"),row.names=FALSE)

# Sensitivity to monthly averaging instead of month-end sampling.
monthly_mean <- function(x) apply.monthly(x,mean,na.rm=TRUE)
dm <- na.omit(merge(monthly_mean(m_raw),monthly_mean(t_raw),join="inner")); colnames(dm)<-c("m30","t10")
dm <- dm["1971-04-01/"]; dm <- dm[index(dm)<=last_complete]; dm$ec<-dm$m30-dm$t10
mean_tests <- unit_tests(dm$ec,"ec_monthly_mean","drift")
mean_fit <- fit_ecm(dm,selected_p)
mean_coef <- rbind(coef_table(mean_fit$m,"Delta m30 - monthly mean"),coef_table(mean_fit$t,"Delta t10 - monthly mean"))
write.csv(mean_tests,file.path(root,"work/monthly_mean_stationarity.csv"),row.names=FALSE)
write.csv(mean_coef,file.path(root,"work/monthly_mean_ecm_coefficients.csv"),row.names=FALSE)

# Expanding one-step forecast comparison, beginning January 2015.
train0 <- d["/2014-12-31"]; lag_train <- do.call(rbind,lapply(1:12,function(p){q<-fit_ecm(train0,p);data.frame(diff_lags=p,AIC_total=q$aic)}))
p_forecast <- lag_train$diff_lags[which.min(lag_train$AIC_total)]
test_idx <- which(index(d)>=as.Date("2015-01-31"))
pred <- list()
for(j in seq_along(test_idx)) {
  i <- test_idx[j]; tr <- d[1:(i-1)]; f <- fit_ecm(tr,p_forecast)
  last_ec <- as.numeric(tail(tr$ec,1)); dm_hist<-as.numeric(diff(tr$m30)); dt_hist<-as.numeric(diff(tr$t10))
  nd <- data.frame(ec_lag=last_ec)
  for(k in 1:p_forecast){nd[[paste0("dm30_l",k)]]<-dm_hist[length(dm_hist)-k+1];nd[[paste0("dt10_l",k)]]<-dt_hist[length(dt_hist)-k+1]}
  mprev<-as.numeric(tail(tr$m30,1));tprev<-as.numeric(tail(tr$t10,1))
  pred[[j]]<-data.frame(date=as.Date(index(d)[i]),actual_m30=as.numeric(d$m30[i]),actual_t10=as.numeric(d$t10[i]),
                        ecm_m30=mprev+predict(f$m,nd),ecm_t10=tprev+predict(f$t,nd),rw_m30=mprev,rw_t10=tprev)
}
pred <- do.call(rbind,pred); write.csv(pred,file.path(root,"work/forecast_comparison.csv"),row.names=FALSE)
rmse <- function(a,b)sqrt(mean((a-b)^2))
forecast_metrics <- data.frame(series=rep(c("m30","t10"),each=2),model=rep(c("ECM","Random walk"),2),
  RMSE=c(rmse(pred$actual_m30,pred$ecm_m30),rmse(pred$actual_m30,pred$rw_m30),rmse(pred$actual_t10,pred$ecm_t10),rmse(pred$actual_t10,pred$rw_t10)))
write.csv(forecast_metrics,file.path(root,"work/forecast_metrics.csv"),row.names=FALSE)

meta <- data.frame(start=as.character(as.Date(start(d))),end=as.character(as.Date(end(d))),n=nrow(d),selected_diff_lags=selected_p,forecast_diff_lags=p_forecast)
write.csv(meta,file.path(root,"work/analysis_metadata.csv"),row.names=FALSE)
cat("sample",meta$start,meta$end,"n",meta$n,"selected p",selected_p,"forecast p",p_forecast,"\n")
print(tests); print(coefs[coefs$term=="ec_lag",]); print(johansen); print(forecast_metrics)
