---
title: "Puppy Supply List 2027"
permalink: /blog/puppy-supply-list-2027/
author: james
date: '2026-12-04T00:00:00-05:00'
image: /uploads/supply-list/supply-list-og.jpg
categories:
  - French Bulldog Care
  - New Puppy Prep
description: >-
  Our free Puppy Supply List for 2027: the food, grooming, home, play and wardrobe picks every French Bulldog puppy needs, with a printable PDF.
tags:
  - Puppy Supply List
  - New Puppy Checklist
  - French Bulldog Puppy
width: full
hubspot_eager: true
---
{%- comment -%}
  The supply list as a blog post. All product content comes from _data/supply_list.yml, which also
  builds the PDF (ruby scripts/supply-list/build-pdf.rb). Edit the data file, not this post.
  Markup lives in _includes/supply-list/ (style, body, schema). The schema include emits the
  BreadcrumbList + ItemList once; jekyll-seo-tag adds the BlogPosting.
{%- endcomment -%}
{%- assign sl = site.data.supply_list -%}
{%- assign img = '/uploads/supply-list/' -%}
{%- assign total = 0 -%}{%- assign musts = 0 -%}
{%- for s in sl.sections -%}{%- if s.feature -%}{%- assign total = total | plus: 1 -%}{%- endif -%}{%- for g in s.groups -%}{%- for i in g.items -%}{%- assign total = total | plus: 1 -%}{%- if i.must -%}{%- assign musts = musts | plus: 1 -%}{%- endif -%}{%- endfor -%}{%- endfor -%}{%- endfor -%}
{% include supply-list/style.html %}
<section class="luna-section--compact" aria-label="Introduction">
  <div class="luna-container luna-container--narrow luna-reveal sl-intro">
    <p>Bringing home a French Bulldog puppy is so much easier when the shopping is already done. This is the list we share with our families, updated for 2027: {{ total }} picks across food, grooming, home, play and wardrobe, picked by Ethical Frenchie.</p>
    <p>Anything marked with a &#9733; is a must-have before your furbaby comes home. Tap any product to shop it, or <a href="{{ sl.pdf }}" target="_blank" rel="noopener">download the printable PDF</a> to take shopping with you.</p>
    <div class="sl-cta">{% include button.html text="View Our Puppies" url="/french-bulldog-puppies/" style="#901941" rounded="true" size="large" %}</div>
  </div>
</section>
{% include supply-list/body.html %}
{% include supply-list/schema.html %}
