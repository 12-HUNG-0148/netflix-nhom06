from pathlib import Path
from zipfile import ZipFile
import pandas as pd
import numpy as np

def prepare_data(raw):
    df=raw.copy(deep=True)
    for col in df.select_dtypes(include=['object','string']).columns:
        df[col]=df[col].str.strip().replace('',pd.NA)
    shifted=df.type.eq('Movie') & df.duration.isna() & df.rating.str.fullmatch(r'\d+ min',na=False)
    df.loc[shifted,'duration']=df.loc[shifted,'rating']
    df.loc[shifted,'rating']=pd.NA
    df['date_added']=pd.to_datetime(df.date_added,format='%B %d, %Y',errors='coerce')
    df['added_year']=df.date_added.dt.year.astype('Int64')
    df['added_month']=df.date_added.dt.month.astype('Int64')
    gap=df.added_year-df.release_year
    df['negative_year_gap']=gap.lt(0).fillna(False).astype(bool)
    df['year_gap']=gap.mask(df.negative_year_gap).astype('Int64')
    df['movie_minutes']=pd.to_numeric(df.duration.str.extract(r'^(\d+) min$')[0],errors='coerce').where(df.type.eq('Movie')).astype('Int64')
    df['tv_seasons']=pd.to_numeric(df.duration.str.extract(r'^(\d+) Seasons?$')[0],errors='coerce').where(df.type.eq('TV Show')).astype('Int64')
    for col in ['director','cast','country','rating']: df[col]=df[col].fillna('Unknown')
    def bridge(col,label):
        b=df[['show_id',col]].copy(); b[col]=b[col].str.split(','); b=b.explode(col)
        b[col]=b[col].str.strip()
        return b.loc[b[col].notna() & b[col].ne('')].drop_duplicates().rename(columns={col:label}).reset_index(drop=True)
    return df,bridge('country','country'),bridge('listed_in','genre'),shifted

def load_data():
    path=Path(__file__).parent/'netflix_titles.csv.zip'
    with ZipFile(path) as z:
        name=next(n for n in z.namelist() if Path(n).name=='netflix_titles.csv')
        return prepare_data(pd.read_csv(z.open(name)))[:3]

def filter_titles(df,countries,genres,types=(),years=(),country_names=(),genre_names=(),ratings=()):
    result=df.copy()
    if types: result=result[result.type.isin(types)]
    if years: result=result[result.added_year.isin(years)]
    if country_names: result=result[result.show_id.isin(countries.loc[countries.country.isin(country_names),'show_id'])]
    if genre_names: result=result[result.show_id.isin(genres.loc[genres.genre.isin(genre_names),'show_id'])]
    if ratings: result=result[result.rating.isin(ratings)]
    return result.copy()

def metrics(df,countries):
    return (df.show_id.nunique(),int(df.type.eq('Movie').sum()),int(df.type.eq('TV Show').sum()),countries.loc[countries.show_id.isin(df.show_id)&countries.country.ne('Unknown'),'country'].nunique())

def period_analysis(df,countries):
    mmdd=df.date_added.dt.month*100+df.date_added.dt.day
    same=df.loc[df.added_year.isin([2020,2021]) & mmdd.le(925)].copy()
    us=set(countries.loc[countries.country.eq('United States'),'show_id'])
    known=set(countries.loc[countries.country.ne('Unknown'),'show_id'])
    same['source_group']=np.where(same.show_id.isin(us),'Có Mỹ',np.where(same.show_id.isin(known),'Khác đã biết','Chưa biết'))
    idx=pd.MultiIndex.from_product([[2020,2021],['Movie','TV Show']],names=['added_year','type'])
    ytd=same.groupby(['added_year','type']).show_id.nunique().reindex(idx,fill_value=0).rename('titles').reset_index()
    groups=['Có Mỹ','Khác đã biết','Chưa biết']
    idx2=pd.MultiIndex.from_product([groups,[2020,2021]],names=['source_group','added_year'])
    delta=same.loc[same.type.eq('TV Show')].groupby(['source_group','added_year']).show_id.nunique().reindex(idx2,fill_value=0).unstack().reindex(groups)
    delta['delta']=delta[2021]-delta[2020]
    quality=same.assign(unknown=~same.show_id.isin(known)).groupby('added_year').agg(total=('show_id','size'),unknown=('unknown','sum')).reindex([2020,2021],fill_value=0)
    quality['pct']=quality.unknown.div(quality.total.replace(0,np.nan))*100
    return ytd,delta,quality
